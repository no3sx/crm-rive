"""Fabriques d'objets pour les tests : des valeurs valides par défaut, modifiables au besoin."""

from datetime import date

from sqlalchemy.orm import Session

from app.models import Item, Sale
from app.models.enums import ItemCategory


def make_item(db: Session, user_id: int, **overrides: object) -> Item:
    values: dict[str, object] = {
        "user_id": user_id,
        "category": ItemCategory.FURNITURE,
        "title": "Togo 1 place Marsala",
        "purchase_date": date(2026, 11, 2),
        "purchase_price": 1_400_00,
        "register_number": 1,
    }
    item = Item(**(values | overrides))
    db.add(item)
    db.flush()
    return item


def make_sale(db: Session, item: Item, **overrides: object) -> Sale:
    values: dict[str, object] = {
        "user_id": item.user_id,
        "item_id": item.id,
        "sale_date": date(2026, 12, 1),
        "sale_price": 2_400_00,
        "channel": "leboncoin",
        "rate_social_bp": 930,
        "rate_income_tax_bp": 0,
        "rate_training_bp": 10,
    }
    sale = Sale(**(values | overrides))
    db.add(sale)
    db.flush()
    return sale
