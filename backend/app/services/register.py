"""Registre des objets achetés : une ligne par pièce, numérotée sans trou, annulations comprises.

Contenu du registre (voir docs/business-rules.md) : lieu d'achat, prix, vendeur et téléphone
s'ils sont connus, justificatifs. Aucune ligne ne disparaît : une pièce annulée garde sa ligne
avec la mention d'annulation.
"""

from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models import Item
from app.models.enums import PhotoKind
from app.schemas.register import RegisterOut, RegisterRow
from app.services.settings import ensure_settings

CONDITION_LABELS = {
    "neuf": "neuf",
    "tres_bon": "très bon état",
    "bon": "bon état",
    "a_nettoyer": "à nettoyer",
    "a_retapisser": "à retapisser",
    "a_reviser": "à réviser",
}


def describe(item: Item) -> str:
    """« Togo 1 place Marsala — Ligne Roset Togo — à nettoyer »."""
    parts = [item.title]
    brand_model = " ".join(part for part in (item.brand, item.model) if part)
    if brand_model and brand_model.lower() not in item.title.lower():
        parts.append(brand_model)
    if item.condition is not None:
        parts.append(CONDITION_LABELS[item.condition.value])
    return " — ".join(parts)


def register_row(item: Item) -> RegisterRow:
    return RegisterRow(
        register_number=item.register_number,
        item_id=item.id,
        purchase_date=item.purchase_date,
        description=describe(item),
        purchase_price=item.purchase_price,
        purchase_payment_method=item.purchase_payment_method,
        purchase_address=item.purchase_address,
        seller_name=item.seller_name,
        seller_phone=item.seller_phone,
        lot_label=(item.lot.label or f"Lot n° {item.lot.id}") if item.lot else None,
        proofs_count=sum(1 for photo in item.photos if photo.kind is PhotoKind.JUSTIFICATIF),
        incomplete=not item.seller_name and not item.purchase_address,
        cancelled_at=item.cancelled_at,
        cancellation_note=item.cancellation_note,
    )


def build_register(
    db: Session, user_id: int, *, date_from: date | None = None, date_to: date | None = None
) -> RegisterOut:
    """Toutes les pièces, annulées comprises, par numéro d'ordre. Bornes de dates incluses."""
    query = (
        select(Item)
        .where(Item.user_id == user_id)
        .options(selectinload(Item.lot), selectinload(Item.photos))
        .order_by(Item.register_number)
    )
    if date_from is not None:
        query = query.where(Item.purchase_date >= date_from)
    if date_to is not None:
        query = query.where(Item.purchase_date <= date_to)
    settings = ensure_settings(db, user_id)
    return RegisterOut(
        business_name=settings.business_name,
        business_siret=settings.business_siret,
        rows=[register_row(item) for item in db.scalars(query)],
    )
