"""Stockage des fichiers (photos). Disque local aujourd'hui ; S3 plus tard sans toucher au reste.

Les fichiers sont désignés par une clé relative (`items/12/3f9a….jpg`), jamais par un chemin
absolu : c'est cette clé qui est enregistrée en base.
"""

import hashlib
import hmac
import time
from pathlib import Path
from typing import Protocol

from app.core.config import get_config


class Storage(Protocol):
    def save(self, key: str, data: bytes) -> None: ...

    def delete(self, key: str) -> None: ...

    def local_path(self, key: str) -> Path | None:
        """Chemin du fichier sur disque, ou None s'il n'existe pas."""
        ...


class LocalStorage:
    def __init__(self, root: Path) -> None:
        self.root = root.resolve()

    def _resolve(self, key: str) -> Path | None:
        path = (self.root / key).resolve()
        # Refuse toute clé qui sortirait du dossier de stockage (« ../ »).
        return path if path.is_relative_to(self.root) else None

    def save(self, key: str, data: bytes) -> None:
        path = self._resolve(key)
        if path is None:
            raise ValueError(f"Clé de stockage invalide : {key}")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)

    def delete(self, key: str) -> None:
        path = self._resolve(key)
        if path is not None:
            path.unlink(missing_ok=True)

    def local_path(self, key: str) -> Path | None:
        path = self._resolve(key)
        return path if path is not None and path.is_file() else None


def get_storage() -> Storage:
    return LocalStorage(get_config().upload_dir)


# Une adresse de photo est valable jusqu'à la fin du lendemain : assez stable pour que le
# navigateur garde l'image en cache, assez courte pour qu'un lien copié cesse vite de marcher.
URL_VALIDITY_STEP = 24 * 3600


def _signature(key: str, expires: int) -> str:
    secret = hashlib.sha256(b"uploads:" + get_config().jwt_secret.encode()).digest()
    return hmac.new(secret, f"{key}\n{expires}".encode(), hashlib.sha256).hexdigest()[:32]


def public_url(key: str, now: float | None = None) -> str:
    """Adresse signée à laquelle l'API sert le fichier (voir routers/uploads.py).

    Une balise <img> ne peut pas envoyer le jeton de connexion : la signature le remplace. Seules
    les réponses de l'API au propriétaire de la photo contiennent une adresse valide.
    """
    current = time.time() if now is None else now
    expires = (int(current) // URL_VALIDITY_STEP + 2) * URL_VALIDITY_STEP
    return f"/uploads/{key}?e={expires}&s={_signature(key, expires)}"


def is_valid_signature(key: str, expires: int, signature: str, now: float | None = None) -> bool:
    current = time.time() if now is None else now
    return expires >= current and hmac.compare_digest(signature, _signature(key, expires))
