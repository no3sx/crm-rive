from typing import Annotated

from fastapi import APIRouter, Depends, File, Form, UploadFile, status

from app.core.deps import CurrentUser, DbSession
from app.models.enums import ItemCategory, ItemStatus, PhotoKind
from app.schemas.expenses import ExpenseIn, ExpenseOut
from app.schemas.items import ItemCancel, ItemCreate, ItemDetailOut, ItemOut, ItemUpdate, PhotoOut
from app.services import expenses, items, photos
from app.services.item_views import item_detail_out, item_out, photo_out
from app.services.storage import Storage, get_storage

router = APIRouter(prefix="/items", tags=["pièces"])

StorageDep = Annotated[Storage, Depends(get_storage)]


@router.get("", response_model=list[ItemOut])
def list_items(
    user: CurrentUser,
    db: DbSession,
    status: ItemStatus | None = None,
    category: ItemCategory | None = None,
    q: str | None = None,
) -> list[ItemOut]:
    found = items.list_items(db, user.id, status=status, category=category, q=q)
    return [item_out(item) for item in found]


@router.post("", response_model=ItemDetailOut, status_code=status.HTTP_201_CREATED)
def create_item(payload: ItemCreate, user: CurrentUser, db: DbSession) -> ItemDetailOut:
    return item_detail_out(items.create_item(db, user.id, payload))


@router.get("/{item_id}", response_model=ItemDetailOut)
def get_item(item_id: int, user: CurrentUser, db: DbSession) -> ItemDetailOut:
    return item_detail_out(items.get_item(db, user.id, item_id))


@router.patch("/{item_id}", response_model=ItemDetailOut)
def update_item(
    item_id: int, payload: ItemUpdate, user: CurrentUser, db: DbSession
) -> ItemDetailOut:
    return item_detail_out(items.update_item(db, user.id, item_id, payload))


@router.delete("/{item_id}", response_model=ItemDetailOut)
def cancel_item(
    item_id: int, payload: ItemCancel, user: CurrentUser, db: DbSession
) -> ItemDetailOut:
    """Annulation avec mention : la ligne reste au registre, avec son numéro d'ordre."""
    return item_detail_out(items.cancel_item(db, user.id, item_id, payload.note))


@router.post("/{item_id}/expenses", response_model=ExpenseOut, status_code=status.HTTP_201_CREATED)
def add_item_expense(
    item_id: int, payload: ExpenseIn, user: CurrentUser, db: DbSession
) -> ExpenseOut:
    return ExpenseOut.model_validate(expenses.add_expense(db, user.id, payload, item_id))


@router.post("/{item_id}/photos", response_model=PhotoOut, status_code=status.HTTP_201_CREATED)
def add_item_photo(
    item_id: int,
    user: CurrentUser,
    db: DbSession,
    storage: StorageDep,
    file: Annotated[UploadFile, File()],
    kind: Annotated[PhotoKind, Form()] = PhotoKind.PIECE,
) -> PhotoOut:
    # Lecture bornée : un octet de plus que la limite suffit à détecter un fichier trop lourd.
    data = file.file.read(photos.MAX_PHOTO_BYTES + 1)
    return photo_out(photos.add_photo(db, storage, user.id, item_id, data, kind))


@router.delete("/{item_id}/photos/{photo_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_item_photo(
    item_id: int, photo_id: int, user: CurrentUser, db: DbSession, storage: StorageDep
) -> None:
    photos.delete_photo(db, storage, user.id, item_id, photo_id)
