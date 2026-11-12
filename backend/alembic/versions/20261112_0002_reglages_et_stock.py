"""Réglages et stock : settings, lots, items, item_photos, expenses

Les listes de valeurs (statut, état, catégorie…) sont stockées en texte, validées par l'application.

Revision ID: 0002
Revises: 0001
Create Date: 2026-11-12
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0002"
down_revision: str | None = "0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "settings",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("rate_social_goods_bp", sa.Integer(), nullable=False),
        sa.Column("rate_income_tax_goods_bp", sa.Integer(), nullable=False),
        sa.Column("rate_training_goods_bp", sa.Integer(), nullable=False),
        sa.Column("rate_social_bnc_bp", sa.Integer(), nullable=True),
        sa.Column("rate_income_tax_bnc_bp", sa.Integer(), nullable=False),
        sa.Column("income_tax_withholding_enabled", sa.Boolean(), nullable=False),
        sa.Column("acre_end_date", sa.Date(), nullable=True),
        sa.Column("acre_rate_social_goods_bp", sa.Integer(), nullable=True),
        sa.Column("acre_rate_social_bnc_bp", sa.Integer(), nullable=True),
        sa.Column("vat_threshold_goods", sa.Integer(), nullable=False),
        sa.Column("vat_threshold_goods_upper", sa.Integer(), nullable=False),
        sa.Column("vat_threshold_services", sa.Integer(), nullable=False),
        sa.Column("vat_threshold_services_upper", sa.Integer(), nullable=False),
        sa.Column("micro_ceiling_goods", sa.Integer(), nullable=False),
        sa.Column("micro_ceiling_services", sa.Integer(), nullable=False),
        sa.Column("activity_start_date", sa.Date(), nullable=True),
        sa.Column("threshold_alert_percents", postgresql.ARRAY(sa.Integer()), nullable=False),
        sa.Column("dac7_amount_threshold", sa.Integer(), nullable=False),
        sa.Column("dac7_sales_count_threshold", sa.Integer(), nullable=False),
        sa.Column("stock_alert_days", postgresql.ARRAY(sa.Integer()), nullable=False),
        sa.Column("min_net_target", sa.Integer(), nullable=False),
        sa.Column("urssaf_frequency", sa.String(length=30), nullable=False),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], name=op.f("fk_settings_user_id_users")),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_settings")),
        sa.UniqueConstraint("user_id", name=op.f("uq_settings_user_id")),
    )
    op.create_table(
        "lots",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("label", sa.String(length=200), nullable=True),
        sa.Column("total_price", sa.Integer(), nullable=False),
        sa.Column("purchase_date", sa.Date(), nullable=False),
        sa.Column("seller_name", sa.String(length=200), nullable=True),
        sa.Column("seller_phone", sa.String(length=30), nullable=True),
        sa.Column("purchase_address", sa.Text(), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint("total_price >= 0", name=op.f("ck_lots_total_price_positive")),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], name=op.f("fk_lots_user_id_users")),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_lots")),
    )
    op.create_index(op.f("ix_lots_user_id"), "lots", ["user_id"], unique=False)
    op.create_table(
        "items",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("lot_id", sa.Integer(), nullable=True),
        sa.Column("category", sa.String(length=30), nullable=False),
        sa.Column("brand", sa.String(length=100), nullable=True),
        sa.Column("model", sa.String(length=100), nullable=True),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("condition", sa.String(length=30), nullable=True),
        sa.Column("status", sa.String(length=30), nullable=False),
        sa.Column("location", sa.String(length=100), nullable=True),
        sa.Column("purchase_date", sa.Date(), nullable=False),
        sa.Column("purchase_price", sa.Integer(), nullable=False),
        sa.Column("purchase_channel", sa.String(length=50), nullable=True),
        sa.Column("purchase_payment_method", sa.String(length=50), nullable=True),
        sa.Column("target_price", sa.Integer(), nullable=True),
        sa.Column("listed_price", sa.Integer(), nullable=True),
        sa.Column("listed_at", sa.Date(), nullable=True),
        sa.Column("register_number", sa.Integer(), nullable=False),
        sa.Column("purchase_address", sa.Text(), nullable=True),
        sa.Column("seller_name", sa.String(length=200), nullable=True),
        sa.Column("seller_phone", sa.String(length=30), nullable=True),
        sa.Column("cancelled_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("cancellation_note", sa.Text(), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "listed_price IS NULL OR listed_price >= 0", name=op.f("ck_items_listed_price_positive")
        ),
        sa.CheckConstraint("purchase_price >= 0", name=op.f("ck_items_purchase_price_positive")),
        sa.CheckConstraint(
            "target_price IS NULL OR target_price >= 0", name=op.f("ck_items_target_price_positive")
        ),
        sa.ForeignKeyConstraint(["lot_id"], ["lots.id"], name=op.f("fk_items_lot_id_lots")),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], name=op.f("fk_items_user_id_users")),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_items")),
        sa.UniqueConstraint("user_id", "register_number", name="uq_items_user_id_register_number"),
    )
    op.create_index(op.f("ix_items_lot_id"), "items", ["lot_id"], unique=False)
    op.create_index(op.f("ix_items_user_id"), "items", ["user_id"], unique=False)
    op.create_table(
        "item_photos",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("item_id", sa.Integer(), nullable=False),
        sa.Column("kind", sa.String(length=30), nullable=False),
        sa.Column("path", sa.String(length=500), nullable=False),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["item_id"], ["items.id"], name=op.f("fk_item_photos_item_id_items")
        ),
        sa.ForeignKeyConstraint(
            ["user_id"], ["users.id"], name=op.f("fk_item_photos_user_id_users")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_item_photos")),
    )
    op.create_index(op.f("ix_item_photos_item_id"), "item_photos", ["item_id"], unique=False)
    op.create_index(op.f("ix_item_photos_user_id"), "item_photos", ["user_id"], unique=False)
    op.create_table(
        "expenses",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("item_id", sa.Integer(), nullable=True),
        sa.Column("type", sa.String(length=30), nullable=False),
        sa.Column("amount", sa.Integer(), nullable=False),
        sa.Column("date", sa.Date(), nullable=False),
        sa.Column("note", sa.Text(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint("amount >= 0", name=op.f("ck_expenses_amount_positive")),
        sa.ForeignKeyConstraint(["item_id"], ["items.id"], name=op.f("fk_expenses_item_id_items")),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], name=op.f("fk_expenses_user_id_users")),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_expenses")),
    )
    op.create_index(op.f("ix_expenses_item_id"), "expenses", ["item_id"], unique=False)
    op.create_index(op.f("ix_expenses_user_id"), "expenses", ["user_id"], unique=False)


def downgrade() -> None:
    op.drop_table("expenses")
    op.drop_table("item_photos")
    op.drop_table("items")
    op.drop_table("lots")
    op.drop_table("settings")
