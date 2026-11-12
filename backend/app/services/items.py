"""Pièces en stock : création, recherche, modification, annulation."""

from datetime import UTC, date, datetime

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, selectinload

from app.models import Item, User
from app.models.enums import ItemCategory, ItemStatus
from app.schemas.items import ItemCreate, ItemUpdate
from app.services.errors import ConflictError, NotFoundError

_WITH_DETAILS = (
    selectinload(Item.photos),
    selectinload(Item.expenses),
    selectinload(Item.lot),
    selectinload(Item.sales),
)


def next_register_number(db: Session, user_id: int) -> int:
    """Prochain numéro d'ordre du registre : dans l'ordre de saisie, jamais réutilisé.

    Le verrou sur l'utilisateur empêche deux saisies simultanées de prendre le même numéro.
    """
    db.execute(select(User.id).where(User.id == user_id).with_for_update())
    last = db.scalar(select(func.max(Item.register_number)).where(Item.user_id == user_id))
    return (last or 0) + 1


def get_item(db: Session, user_id: int, item_id: int) -> Item:
    item = db.scalar(
        select(Item).where(Item.id == item_id, Item.user_id == user_id).options(*_WITH_DETAILS)
    )
    if item is None:
        raise NotFoundError("Cette pièce n'existe pas.")
    return item


def list_items(
    db: Session,
    user_id: int,
    *,
    status: ItemStatus | None = None,
    category: ItemCategory | None = None,
    q: str | None = None,
) -> list[Item]:
    """Pièces de l'utilisateur, les plus récentes d'abord. Les pièces annulées sont exclues."""
    query = select(Item).where(Item.user_id == user_id, Item.cancelled_at.is_(None))
    if status is not None:
        query = query.where(Item.status == status)
    if category is not None:
        query = query.where(Item.category == category)
    for word in (q or "").split():
        pattern = f"%{word}%"
        query = query.where(
            or_(
                Item.title.ilike(pattern),
                Item.brand.ilike(pattern),
                Item.model.ilike(pattern),
                Item.location.ilike(pattern),
                Item.seller_name.ilike(pattern),
            )
        )
    query = query.order_by(Item.register_number.desc()).options(*_WITH_DETAILS)
    return list(db.scalars(query))


def _apply_status(item: Item, status: ItemStatus, today: date) -> None:
    item.status = status
    # La date de mise en vente sert aux alertes de stock : posée à la première mise en vente.
    if status is ItemStatus.EN_VENTE and item.listed_at is None:
        item.listed_at = today


def create_item(db: Session, user_id: int, data: ItemCreate, today: date | None = None) -> Item:
    if data.status is ItemStatus.VENDU:
        raise ConflictError("Une pièce ne se crée pas « vendue » : enregistre d'abord l'achat.")
    values = data.model_dump(exclude={"status"})
    item = Item(user_id=user_id, register_number=next_register_number(db, user_id), **values)
    _apply_status(item, data.status, today or date.today())
    db.add(item)
    db.commit()
    return get_item(db, user_id, item.id)


def update_item(
    db: Session, user_id: int, item_id: int, data: ItemUpdate, today: date | None = None
) -> Item:
    item = get_item(db, user_id, item_id)
    if item.cancelled_at is not None:
        raise ConflictError("Cette pièce est annulée : elle ne peut plus être modifiée.")
    changes = data.model_dump(exclude_unset=True)

    if "purchase_price" in changes and changes["purchase_price"] != item.purchase_price:
        if item.lot_id is not None:
            raise ConflictError(
                "Cette pièce fait partie d'un lot : modifie la répartition du prix depuis le lot."
            )

    new_status = changes.pop("status", None)
    if new_status is not None and new_status is not item.status:
        if item.status is ItemStatus.VENDU:
            raise ConflictError("Cette pièce est vendue : annule d'abord la vente.")
        if new_status is ItemStatus.VENDU:
            raise ConflictError("Pour passer une pièce en « vendu », enregistre la vente.")
        _apply_status(item, new_status, today or date.today())

    for name, value in changes.items():
        setattr(item, name, value)
    db.commit()
    return get_item(db, user_id, item.id)


def cancel_item(db: Session, user_id: int, item_id: int, note: str) -> Item:
    """Annule une pièce avec une mention. La ligne et son numéro d'ordre restent au registre."""
    item = get_item(db, user_id, item_id)
    if item.cancelled_at is not None:
        raise ConflictError("Cette pièce est déjà annulée.")
    if item.status is ItemStatus.VENDU:
        raise ConflictError("Cette pièce est vendue : annule d'abord la vente.")
    item.cancelled_at = datetime.now(UTC)
    item.cancellation_note = note
    db.commit()
    return get_item(db, user_id, item.id)
