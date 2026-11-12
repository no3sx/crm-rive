from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import FileResponse

from app.services.storage import Storage, get_storage

router = APIRouter(prefix="/uploads", tags=["fichiers"])


@router.get("/{key:path}")
def get_upload(key: str, storage: Annotated[Storage, Depends(get_storage)]) -> FileResponse:
    """Sert une photo. Pas de jeton : une balise <img> ne peut pas en envoyer.

    La protection repose sur le nom aléatoire du fichier, impossible à deviner.
    """
    path = storage.local_path(key)
    if path is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Fichier introuvable.")
    # Le contenu d'une clé ne change jamais : le navigateur peut le garder en cache.
    return FileResponse(path, headers={"Cache-Control": "private, max-age=31536000, immutable"})
