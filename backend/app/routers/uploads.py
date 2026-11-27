from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Response, status

from app.services.storage import Storage, content_type, get_storage, is_valid_signature

router = APIRouter(prefix="/uploads", tags=["fichiers"])


@router.get("/{key:path}")
def get_upload(
    key: str,
    storage: Annotated[Storage, Depends(get_storage)],
    e: int = 0,
    s: str = "",
) -> Response:
    """Sert une photo à partir d'une adresse signée (`e` : expiration, `s` : signature).

    Pas de jeton : une balise <img> ne peut pas en envoyer. Sans signature valide, la réponse
    est la même que pour un fichier inexistant.
    """
    data = storage.read(key) if is_valid_signature(key, e, s) else None
    if data is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Fichier introuvable.")
    return Response(
        content=data,
        media_type=content_type(key),
        headers={"Cache-Control": "private, max-age=86400", "X-Content-Type-Options": "nosniff"},
    )
