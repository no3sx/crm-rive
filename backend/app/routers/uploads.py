from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import FileResponse

from app.services.storage import Storage, get_storage, is_valid_signature

router = APIRouter(prefix="/uploads", tags=["fichiers"])


@router.get("/{key:path}")
def get_upload(
    key: str,
    storage: Annotated[Storage, Depends(get_storage)],
    e: int = 0,
    s: str = "",
) -> FileResponse:
    """Sert une photo à partir d'une adresse signée (`e` : expiration, `s` : signature).

    Pas de jeton : une balise <img> ne peut pas en envoyer. Sans signature valide, la réponse
    est la même que pour un fichier inexistant.
    """
    path = storage.local_path(key) if is_valid_signature(key, e, s) else None
    if path is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Fichier introuvable.")
    return FileResponse(
        path,
        headers={"Cache-Control": "private, max-age=86400", "X-Content-Type-Options": "nosniff"},
    )
