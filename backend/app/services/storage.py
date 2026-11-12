"""Stockage des fichiers (photos). Disque local aujourd'hui ; S3 plus tard sans toucher au reste.

Les fichiers sont désignés par une clé relative (`items/12/3f9a….jpg`), jamais par un chemin
absolu : c'est cette clé qui est enregistrée en base.
"""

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


def public_url(key: str) -> str:
    """Adresse à laquelle l'API sert le fichier (voir routers/uploads.py)."""
    return f"/uploads/{key}"
