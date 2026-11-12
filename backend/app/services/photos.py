"""Photos d'une pièce et justificatifs d'achat (captures de la conversation, reçus)."""

from uuid import uuid4

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import ItemPhoto
from app.models.enums import PhotoKind
from app.services.errors import ConflictError, InvalidError, NotFoundError
from app.services.items import get_item
from app.services.storage import Storage

MAX_PHOTO_BYTES = 12 * 1024 * 1024


def detect_image_extension(data: bytes) -> str | None:
    """Reconnaît le format à partir des premiers octets (le nom du fichier n'est pas fiable)."""
    if data.startswith(b"\xff\xd8\xff"):
        return "jpg"
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "webp"
    return None


def add_photo(
    db: Session, storage: Storage, user_id: int, item_id: int, data: bytes, kind: PhotoKind
) -> ItemPhoto:
    item = get_item(db, user_id, item_id)
    if item.cancelled_at is not None:
        raise ConflictError("Cette pièce est annulée : impossible d'y ajouter une photo.")
    if len(data) > MAX_PHOTO_BYTES:
        raise InvalidError("Photo trop lourde (12 Mo maximum).")
    extension = detect_image_extension(data)
    if extension is None:
        raise InvalidError("Format d'image non reconnu : envoie un fichier JPEG, PNG ou WebP.")

    # Nom aléatoire : l'adresse d'une photo ne se devine pas.
    key = f"items/{item.id}/{uuid4().hex}.{extension}"
    storage.save(key, data)
    last_position = db.scalar(
        select(func.max(ItemPhoto.position)).where(ItemPhoto.item_id == item.id)
    )
    photo = ItemPhoto(
        user_id=user_id,
        item_id=item.id,
        kind=kind,
        path=key,
        position=0 if last_position is None else last_position + 1,
    )
    db.add(photo)
    db.commit()
    return photo


def delete_photo(db: Session, storage: Storage, user_id: int, item_id: int, photo_id: int) -> None:
    photo = db.scalar(
        select(ItemPhoto).where(
            ItemPhoto.id == photo_id, ItemPhoto.item_id == item_id, ItemPhoto.user_id == user_id
        )
    )
    if photo is None:
        raise NotFoundError("Cette photo n'existe pas.")
    key = photo.path
    db.delete(photo)
    db.commit()
    storage.delete(key)
