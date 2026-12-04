"""Données fictives pour la démonstration : `make demo`.

Remplit une base dont le nom se termine par « demo » (jamais la base de travail) avec un stock,
des ventes, des frais, des prestations et des relevés de prix. Les dates sont relatives au jour
du lancement, pour que le tableau de bord ait toujours quelque chose à montrer.
"""

import sys
from datetime import date, timedelta

from sqlalchemy import func, select
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session

from app.core.config import get_config
from app.core.db import SessionLocal
from app.models import Item
from app.models.enums import ActivityType, ExpenseType, ItemCondition, ItemStatus
from app.schemas.expenses import ExpenseIn
from app.schemas.items import ItemCreate
from app.schemas.lots import LotCreate, LotItemIn
from app.schemas.other_revenues import OtherRevenueIn
from app.schemas.price_references import PriceReferenceIn
from app.schemas.sales import SaleIn
from app.scripts.demo_data import (
    EXPENSES,
    FURNITURE,
    LISTINGS,
    PIECES,
    REFERENCES,
    SALES,
    SERVICE_REVENUES,
)
from app.services.accounts import sync_admin_user
from app.services.expenses import add_expense
from app.services.items import create_item
from app.services.lots import create_lot
from app.services.other_revenues import add_other_revenue
from app.services.price_references import add_reference
from app.services.sales import sell_item
from app.services.settings import update_settings

TODAY = date.today()


def ago(days: int) -> date:
    return TODAY - timedelta(days=days)


def euros(amount: float) -> int:
    return round(amount * 100)


def seed_pieces(db: Session, user_id: int) -> dict[str, int]:
    ids: dict[str, int] = {}
    for title, category, brand, model, condition, price, days, channel, seller in PIECES:
        status, target, listed, listed_days = LISTINGS.get(
            title, (ItemStatus.EN_VENTE, None, None, None)
        )
        data = ItemCreate(
            title=title,
            category=category,
            brand=brand,
            model=model,
            condition=condition,
            purchase_price=euros(price),
            purchase_date=ago(days),
            purchase_channel=channel,
            purchase_payment_method="Virement" if price >= 500 else "Espèces",
            seller_name=seller,
            purchase_address="Lyon 6e" if seller else None,
            location="Atelier" if category is FURNITURE else "Bureau",
            status=status,
            target_price=euros(target) if target else None,
            listed_price=euros(listed) if listed else None,
            listed_at=ago(listed_days) if listed_days else None,
        )
        ids[title] = create_item(db, user_id, data, today=TODAY).id
    return ids


def seed_lot(db: Session, user_id: int) -> None:
    chairs = [
        LotItemIn(
            title=f"Chaise Cesca B32 n°{n}",
            brand="Thonet",
            model="Cesca B32",
            condition=ItemCondition.A_NETTOYER,
            target_price=euros(140),
        )
        for n in (1, 2, 3)
    ]
    data = LotCreate(
        label="Lot de 3 chaises Cesca",
        total_price=euros(210),
        purchase_date=ago(26),
        purchase_channel="leboncoin",
        seller_name="Mme Fontaine",
        items=chairs,
    )
    create_lot(db, user_id, data)


def seed(db: Session, user_id: int) -> None:
    """Remplit le compte : stock, lot, frais, ventes, prestations, relevés de prix."""
    update_settings(
        db, user_id, {"business_name": "Atelier Démo", "business_siret": "000 000 000 00000"}
    )
    ids = seed_pieces(db, user_id)
    seed_lot(db, user_id)
    for title, expenses in EXPENSES.items():
        for kind, amount, days in expenses:
            add_expense(
                db,
                user_id,
                ExpenseIn(type=kind, amount=euros(amount), date=ago(days)),
                ids[title],
            )
    for title, (price, days, channel, charged, fees, cost) in SALES.items():
        sale = SaleIn(
            sale_price=euros(price),
            sale_date=ago(days),
            channel=channel,
            shipping_charged=euros(charged),
            platform_fees=euros(fees),
            shipping_cost=euros(cost),
        )
        sell_item(db, user_id, ids[title], sale, today=TODAY)
    add_expense(
        db,
        user_id,
        ExpenseIn(
            type=ExpenseType.AUTRE,
            amount=euros(35),
            date=ago(20),
            note="Cartons et papier bulle",
        ),
    )
    for days, amount in SERVICE_REVENUES:
        add_other_revenue(
            db,
            user_id,
            OtherRevenueIn(
                date=ago(days),
                amount=euros(amount),
                activity_type=ActivityType.SERVICES_BNC,
                label="Mission de développement web",
            ),
        )
    for brand, model, condition, price, days, source, sold in REFERENCES:
        add_reference(
            db,
            user_id,
            PriceReferenceIn(
                brand=brand,
                model=model,
                condition=condition,
                price=euros(price),
                observed_at=ago(days),
                source=source,
                is_sold_price=sold,
            ),
        )


def main() -> int:
    config = get_config()
    database = make_url(config.database_url).database or ""
    if not database.endswith("demo"):
        print(
            f"Refusé : la base « {database} » n'est pas une base de démonstration (nom en …demo)."
        )
        return 1
    with SessionLocal() as db:
        user = sync_admin_user(
            db, config.admin_email or "demo@example.com", config.admin_password or ""
        )
        if db.scalar(select(func.count()).select_from(Item).where(Item.user_id == user.id)):
            print("La base de démonstration est déjà remplie.")
            return 0
        seed(db, user.id)
    print("Base de démonstration remplie.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
