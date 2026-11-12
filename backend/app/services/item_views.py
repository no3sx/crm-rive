"""Mise en forme des pièces pour l'API, avec leurs valeurs calculées."""

from datetime import date

from app.models import Item, ItemPhoto, Lot
from app.models.enums import PhotoKind
from app.schemas.expenses import ExpenseOut
from app.schemas.items import ItemDetailOut, ItemOut, LotSummary, PhotoOut
from app.schemas.lots import LotOut
from app.services import margin
from app.services.sale_views import sale_out
from app.services.storage import public_url


def _computed(item: Item, today: date) -> dict[str, object]:
    expenses_total = sum(expense.amount for expense in item.expenses)
    # Une pièce vendue cesse de vieillir en stock le jour de sa vente.
    active_sale = next((sale for sale in item.sales if sale.cancelled_at is None), None)
    until = active_sale.sale_date if active_sale else today
    cover = next((photo for photo in item.photos if photo.kind is PhotoKind.PIECE), None)
    return {
        "cover_photo_url": public_url(cover.path) if cover else None,
        "expenses_total": expenses_total,
        "cost_price": margin.cost_price(item.purchase_price, expenses_total),
        "days_in_stock": margin.days_in_stock(item.purchase_date, until),
    }


def _columns(item: Item) -> dict[str, object]:
    return {column.key: getattr(item, column.key) for column in Item.__table__.columns}


def photo_out(photo: ItemPhoto) -> PhotoOut:
    return PhotoOut(
        id=photo.id, kind=photo.kind, url=public_url(photo.path), position=photo.position
    )


def item_out(item: Item, today: date | None = None) -> ItemOut:
    return ItemOut(**_columns(item), **_computed(item, today or date.today()))


def item_detail_out(item: Item, today: date | None = None) -> ItemDetailOut:
    return ItemDetailOut(
        **_columns(item),
        **_computed(item, today or date.today()),
        photos=[photo_out(photo) for photo in item.photos],
        expenses=[ExpenseOut.model_validate(expense) for expense in item.expenses],
        lot=LotSummary.model_validate(item.lot) if item.lot else None,
        sales=[sale_out(sale) for sale in item.sales],
    )


def lot_out(lot: Lot, today: date | None = None) -> LotOut:
    return LotOut(
        **{column.key: getattr(lot, column.key) for column in Lot.__table__.columns},
        items=[item_out(item, today) for item in lot.items],
    )
