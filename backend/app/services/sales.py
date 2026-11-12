"""Ventes : enregistrement (bouton « Vendre »), annulation, recherche."""

from datetime import UTC, date, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models import Item, Sale
from app.models.enums import ItemStatus
from app.schemas.sales import SaleIn
from app.services import margin
from app.services.errors import ConflictError, InvalidError, NotFoundError
from app.services.items import get_item
from app.services.settings import ensure_settings

_WITH_ITEM = (
    selectinload(Sale.item).selectinload(Item.expenses),
    selectinload(Sale.item).selectinload(Item.photos),
)


def normalize_channel(channel: str) -> str:
    """« Leboncoin », « leboncoin » : un seul canal pour les filtres et les cumuls par canal."""
    return " ".join(channel.lower().split())


def get_sale(db: Session, user_id: int, sale_id: int) -> Sale:
    sale = db.scalar(
        select(Sale).where(Sale.id == sale_id, Sale.user_id == user_id).options(*_WITH_ITEM)
    )
    if sale is None:
        raise NotFoundError("Cette vente n'existe pas.")
    return sale


def sell_item(
    db: Session, user_id: int, item_id: int, data: SaleIn, today: date | None = None
) -> Sale:
    """Crée la vente, fige les taux en vigueur à la date de vente, passe la pièce en « vendu »."""
    item = get_item(db, user_id, item_id)
    if item.cancelled_at is not None:
        raise ConflictError("Cette pièce est annulée : elle ne peut pas être vendue.")
    if item.status is ItemStatus.VENDU:
        raise ConflictError("Cette pièce est déjà vendue.")
    if data.sale_date < item.purchase_date:
        raise InvalidError("La date de vente ne peut pas précéder la date d'achat.")
    if data.sale_date > (today or date.today()):
        raise InvalidError("La date de vente ne peut pas être dans le futur.")

    rates = margin.goods_rates(ensure_settings(db, user_id), data.sale_date)
    sale = Sale(
        user_id=user_id,
        item=item,  # tient aussi à jour l'historique des ventes de la pièce
        rate_social_bp=rates.social_bp,
        rate_income_tax_bp=rates.income_tax_bp,
        rate_training_bp=rates.training_bp,
        **data.model_dump(exclude={"channel"}),
        channel=normalize_channel(data.channel),
    )
    db.add(sale)
    item.status = ItemStatus.VENDU
    db.commit()
    return get_sale(db, user_id, sale.id)


def cancel_sale(db: Session, user_id: int, sale_id: int, note: str | None) -> Sale:
    """La vente reste en base mais sort du chiffre d'affaires ; la pièce repasse « en vente »."""
    sale = get_sale(db, user_id, sale_id)
    if sale.cancelled_at is not None:
        raise ConflictError("Cette vente est déjà annulée.")
    sale.cancelled_at = datetime.now(UTC)
    sale.cancellation_note = note
    sale.item.status = ItemStatus.EN_VENTE
    db.commit()
    return get_sale(db, user_id, sale.id)


def list_sales(
    db: Session,
    user_id: int,
    *,
    date_from: date | None = None,
    date_to: date | None = None,
    channel: str | None = None,
) -> list[Sale]:
    """Ventes non annulées, les plus récentes d'abord. Les bornes de dates sont incluses."""
    query = select(Sale).where(Sale.user_id == user_id, Sale.cancelled_at.is_(None))
    if date_from is not None:
        query = query.where(Sale.sale_date >= date_from)
    if date_to is not None:
        query = query.where(Sale.sale_date <= date_to)
    if channel:
        query = query.where(Sale.channel == normalize_channel(channel))
    query = query.order_by(Sale.sale_date.desc(), Sale.id.desc()).options(*_WITH_ITEM)
    return list(db.scalars(query))
