"""Stockage des fichiers (photos) : sur disque (serveur) ou en base (hébergement sans disque).

Les fichiers sont désignés par une clé relative (`items/12/3f9a….jpg`), jamais par un chemin
absolu : c'est cette clé qui est enregistrée en base.
"""

import hashlib
import hmac
import time
from pathlib import Path
from typing import Annotated, Protocol

from fastapi import Depends
from sqlalchemy import delete
from sqlalchemy.orm import Session

from app.core.config import get_config
from app.core.db import get_db
from app.models.stored_file import StoredFile

CONTENT_TYPES = {"jpg": "image/jpeg", "png": "image/png", "webp": "image/webp"}


class Storage(Protocol):
    def save(self, key: str, data: bytes) -> None: ...

    def delete(self, key: str) -> None: ...

    def read(self, key: str) -> bytes | None:
        """Contenu du fichier, ou None s'il n'existe pas."""
        ...


class LocalStorage:
    """Fichiers sur le disque du serveur."""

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

    def read(self, key: str) -> bytes | None:
        path = self._resolve(key)
        return path.read_bytes() if path is not None and path.is_file() else None


class DatabaseStorage:
    """Fichiers en base, dans la même session que la requête.

    `save` ne valide pas : le fichier est enregistré avec la photo, au même `commit`, ou pas du
    tout. `delete` valide, car il suit la suppression (déjà validée) de la photo.
    """

    def __init__(self, db: Session) -> None:
        self.db = db

    def save(self, key: str, data: bytes) -> None:
        self.db.merge(StoredFile(key=key, data=data))

    def delete(self, key: str) -> None:
        self.db.execute(delete(StoredFile).where(StoredFile.key == key))
        self.db.commit()

    def read(self, key: str) -> bytes | None:
        stored = self.db.get(StoredFile, key)
        return stored.data if stored is not None else None


def get_storage(db: Annotated[Session, Depends(get_db)]) -> Storage:
    config = get_config()
    if config.storage_backend == "database":
        return DatabaseStorage(db)
    return LocalStorage(config.upload_dir)


def content_type(key: str) -> str:
    return CONTENT_TYPES.get(key.rsplit(".", 1)[-1].lower(), "application/octet-stream")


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
