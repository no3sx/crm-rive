"""Données de démonstration : cohérentes avec les règles métier, jamais sur la base de travail."""

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Item, User
from app.models.enums import ItemStatus
from app.scripts import seed_demo
from app.scripts.demo_data import PIECES, SALES


def test_refuses_a_database_that_is_not_a_demo(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg://u:p@localhost:5433/crm_rive")
    seed_demo.get_config.cache_clear()
    try:
        assert seed_demo.main() == 1
    finally:
        seed_demo.get_config.cache_clear()


def test_seed_creates_stock_and_sales(db: Session, user: User) -> None:
    seed_demo.seed(db, user.id)

    count = select(func.count()).select_from(Item).where(Item.user_id == user.id)
    assert db.scalar(count) == len(PIECES) + 3  # pièces seules + lot de trois chaises
    sold = count.where(Item.status == ItemStatus.VENDU)
    assert db.scalar(sold) == len(SALES)
