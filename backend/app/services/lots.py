"""Lots : achats groupés dont le prix total est réparti entre les pièces."""

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models import Item, Lot
from app.schemas.lots import LotCreate, LotPriceIn
from app.services.errors import ConflictError, InvalidError, NotFoundError
from app.services.items import next_register_number

_PURCHASE_FIELDS = (
    "purchase_date",
    "purchase_channel",
    "purchase_payment_method",
    "purchase_address",
    "seller_name",
    "seller_phone",
)


def split_evenly(total: int, count: int) -> list[int]:
    """Répartit `total` centimes en `count` parts égales ; les centimes restants vont aux premières.

    La somme des parts est toujours exactement `total`.
    """
    if count <= 0:
        raise ValueError("Il faut au moins une part.")
    share, remainder = divmod(total, count)
    return [share + 1 if index < remainder else share for index in range(count)]


def _euros(cents: int) -> str:
    """12345678 → « 123 456,78 € », pour les messages d'erreur."""
    whole, rest = divmod(cents, 100)
    return f"{whole:,}".replace(",", " ") + f",{rest:02d} €"


def _check_sum(prices: list[int], total: int) -> None:
    if sum(prices) != total:
        raise InvalidError(
            f"La somme des prix des pièces ({_euros(sum(prices))}) "
            f"doit être égale au prix du lot ({_euros(total)})."
        )


def get_lot(db: Session, user_id: int, lot_id: int) -> Lot:
    lot = db.scalar(
        select(Lot)
        .where(Lot.id == lot_id, Lot.user_id == user_id)
        .options(
            selectinload(Lot.items).selectinload(Item.photos),
            selectinload(Lot.items).selectinload(Item.expenses),
            selectinload(Lot.items).selectinload(Item.sales),
        )
    )
    if lot is None:
        raise NotFoundError("Ce lot n'existe pas.")
    return lot


def create_lot(db: Session, user_id: int, data: LotCreate) -> Lot:
    """Crée le lot et ses pièces : une ligne de registre par pièce, avec renvoi au lot."""
    if data.items[0].purchase_price is None:
        prices = split_evenly(data.total_price, len(data.items))
    else:
        prices = [item.purchase_price or 0 for item in data.items]
        _check_sum(prices, data.total_price)

    purchase = data.model_dump(include=set(_PURCHASE_FIELDS))
    lot = Lot(
        user_id=user_id,
        label=data.label,
        total_price=data.total_price,
        notes=data.notes,
        **{name: purchase[name] for name in _PURCHASE_FIELDS if hasattr(Lot, name)},
    )
    db.add(lot)
    db.flush()

    number = next_register_number(db, user_id)
    for offset, (piece, price) in enumerate(zip(data.items, prices, strict=True)):
        db.add(
            Item(
                user_id=user_id,
                lot_id=lot.id,
                register_number=number + offset,
                purchase_price=price,
                **purchase,
                **piece.model_dump(exclude={"purchase_price"}),
            )
        )
    db.commit()
    return get_lot(db, user_id, lot.id)


def update_lot_prices(db: Session, user_id: int, lot_id: int, prices: list[LotPriceIn]) -> Lot:
    """Répartition à la main : toutes les pièces du lot, somme égale au prix du lot au centime."""
    lot = get_lot(db, user_id, lot_id)
    by_id = {price.item_id: price.purchase_price for price in prices}
    if len(by_id) != len(prices) or set(by_id) != {item.id for item in lot.items}:
        raise InvalidError("Indique un prix pour chaque pièce du lot, une seule fois.")
    _check_sum(list(by_id.values()), lot.total_price)
    if any(
        item.cancelled_at is not None and by_id[item.id] != item.purchase_price
        for item in lot.items
    ):
        raise ConflictError("Le prix d'une pièce annulée ne peut plus être modifié.")
    for item in lot.items:
        item.purchase_price = by_id[item.id]
    db.commit()
    return get_lot(db, user_id, lot.id)
