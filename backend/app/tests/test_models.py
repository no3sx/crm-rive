"""Schéma de la base : contraintes d'intégrité portées par les tables elles-mêmes."""

from datetime import UTC, date, datetime

import pytest
from sqlalchemy import Engine, inspect
from sqlalchemy.exc import IntegrityError, StatementError
from sqlalchemy.orm import Session

from app.models import Base, Expense, ItemPhoto, Lot, Settings, User
from app.models.enums import ExpenseType, ItemStatus, PhotoKind
from app.services.accounts import sync_admin_user
from app.services.settings import DEFAULT_SETTINGS
from app.tests.factories import make_item, make_sale


def test_every_business_table_has_a_required_user_id(engine: Engine) -> None:
    inspector = inspect(engine)
    # stored_files : table technique (contenu des photos), l'accès passe par item_photos.
    technical = {"users", "alembic_version", "stored_files"}
    tables = set(inspector.get_table_names()) - technical

    assert tables == set(Base.metadata.tables) - technical
    for table in tables:
        columns = {column["name"]: column for column in inspector.get_columns(table)}
        assert "user_id" in columns, f"{table} n'a pas de user_id"
        assert columns["user_id"]["nullable"] is False, f"{table}.user_id accepte NULL"


def test_item_with_lot_photos_and_expenses(db: Session, user: User) -> None:
    lot = Lot(user_id=user.id, total_price=3_000_00, purchase_date=date(2026, 11, 2))
    db.add(lot)
    db.flush()
    item = make_item(
        db,
        user.id,
        lot_id=lot.id,
        purchase_address="12 rue des Lilas, 69003 Lyon",
        seller_name="M. Durand",
        seller_phone="06 12 34 56 78",
    )
    db.add_all(
        [
            ItemPhoto(user_id=user.id, item_id=item.id, path="items/1/a.jpg"),
            ItemPhoto(
                user_id=user.id,
                item_id=item.id,
                path="items/1/conversation.png",
                kind=PhotoKind.JUSTIFICATIF,
            ),
            Expense(
                user_id=user.id,
                item_id=item.id,
                type=ExpenseType.NETTOYAGE,
                amount=200_00,
                date=date(2026, 11, 5),
            ),
            # Frais général : aucune pièce rattachée.
            Expense(user_id=user.id, type=ExpenseType.AUTRE, amount=15_00, date=date(2026, 11, 6)),
        ]
    )
    db.flush()
    db.expire_all()

    assert item.status is ItemStatus.ACHETE
    assert item.cancelled_at is None
    assert item.created_at is not None and item.updated_at is not None


def test_register_number_is_unique_per_user(db: Session, user: User) -> None:
    make_item(db, user.id, register_number=1)

    with pytest.raises(IntegrityError), db.begin_nested():
        make_item(db, user.id, register_number=1)

    other = User(email="autre@example.com", password_hash="x")
    db.add(other)
    db.flush()
    make_item(db, other.id, register_number=1)


def test_only_one_active_sale_per_item(db: Session, user: User) -> None:
    item = make_item(db, user.id)
    first = make_sale(db, item)

    with pytest.raises(IntegrityError), db.begin_nested():
        make_sale(db, item)

    # Une vente annulée reste en base et libère la pièce pour une nouvelle vente.
    first.cancelled_at = datetime.now(UTC)
    db.flush()
    make_sale(db, item)


def test_amounts_cannot_be_negative(db: Session, user: User) -> None:
    with pytest.raises(IntegrityError), db.begin_nested():
        make_item(db, user.id, purchase_price=-1)

    item = make_item(db, user.id)
    with pytest.raises(IntegrityError), db.begin_nested():
        make_sale(db, item, platform_fees=-1)


def test_unknown_status_is_rejected(db: Session, user: User) -> None:
    with pytest.raises(StatementError), db.begin_nested():
        make_item(db, user.id, status="perdu")


def test_one_settings_row_per_user(db: Session, user: User) -> None:
    with pytest.raises(IntegrityError), db.begin_nested():
        db.add(Settings(user_id=user.id, **DEFAULT_SETTINGS))
        db.flush()


def test_renaming_the_account_keeps_its_settings(db: Session, user: User) -> None:
    renamed = sync_admin_user(db, "nouveau@example.com", "autre-mot-de-passe")

    assert renamed.id == user.id
    assert db.query(Settings).filter_by(user_id=user.id).count() == 1
