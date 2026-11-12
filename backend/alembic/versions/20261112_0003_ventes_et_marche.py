"""Ventes et marché : sales, other_revenues, price_references, leads

Les listes de valeurs (statut, état, catégorie…) sont stockées en texte, validées par l'application.

Revision ID: 0003
Revises: 0002
Create Date: 2026-11-12
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0003"
down_revision: str | None = "0002"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "sales",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("item_id", sa.Integer(), nullable=False),
        sa.Column("sale_date", sa.Date(), nullable=False),
        sa.Column("sale_price", sa.Integer(), nullable=False),
        sa.Column("shipping_charged", sa.Integer(), nullable=False),
        sa.Column("platform_fees", sa.Integer(), nullable=False),
        sa.Column("shipping_cost", sa.Integer(), nullable=False),
        sa.Column("channel", sa.String(length=50), nullable=False),
        sa.Column("payment_method", sa.String(length=50), nullable=True),
        sa.Column("buyer_name", sa.String(length=200), nullable=True),
        sa.Column("rate_social_bp", sa.Integer(), nullable=False),
        sa.Column("rate_income_tax_bp", sa.Integer(), nullable=False),
        sa.Column("rate_training_bp", sa.Integer(), nullable=False),
        sa.Column("cancelled_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("cancellation_note", sa.Text(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint("platform_fees >= 0", name=op.f("ck_sales_platform_fees_positive")),
        sa.CheckConstraint("sale_price >= 0", name=op.f("ck_sales_sale_price_positive")),
        sa.CheckConstraint(
            "shipping_charged >= 0", name=op.f("ck_sales_shipping_charged_positive")
        ),
        sa.CheckConstraint("shipping_cost >= 0", name=op.f("ck_sales_shipping_cost_positive")),
        sa.ForeignKeyConstraint(["item_id"], ["items.id"], name=op.f("fk_sales_item_id_items")),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], name=op.f("fk_sales_user_id_users")),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_sales")),
    )
    op.create_index(op.f("ix_sales_item_id"), "sales", ["item_id"], unique=False)
    op.create_index(op.f("ix_sales_user_id"), "sales", ["user_id"], unique=False)
    op.create_index(
        "uq_sales_item_id_active",
        "sales",
        ["item_id"],
        unique=True,
        postgresql_where=sa.text("cancelled_at IS NULL"),
    )
    op.create_table(
        "other_revenues",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("date", sa.Date(), nullable=False),
        sa.Column("amount", sa.Integer(), nullable=False),
        sa.Column("activity_type", sa.String(length=30), nullable=False),
        sa.Column("label", sa.String(length=200), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint("amount >= 0", name=op.f("ck_other_revenues_amount_positive")),
        sa.ForeignKeyConstraint(
            ["user_id"], ["users.id"], name=op.f("fk_other_revenues_user_id_users")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_other_revenues")),
    )
    op.create_index(op.f("ix_other_revenues_user_id"), "other_revenues", ["user_id"], unique=False)
    op.create_table(
        "price_references",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("brand", sa.String(length=100), nullable=False),
        sa.Column("model", sa.String(length=100), nullable=False),
        sa.Column("variant", sa.String(length=100), nullable=True),
        sa.Column("condition", sa.String(length=30), nullable=True),
        sa.Column("price", sa.Integer(), nullable=False),
        sa.Column("source", sa.String(length=100), nullable=True),
        sa.Column("observed_at", sa.Date(), nullable=False),
        sa.Column("is_sold_price", sa.Boolean(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint("price >= 0", name=op.f("ck_price_references_price_positive")),
        sa.ForeignKeyConstraint(
            ["user_id"], ["users.id"], name=op.f("fk_price_references_user_id_users")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_price_references")),
    )
    op.create_index(
        "ix_price_references_brand_model",
        "price_references",
        ["user_id", "brand", "model"],
        unique=False,
    )
    op.create_index(
        op.f("ix_price_references_user_id"), "price_references", ["user_id"], unique=False
    )
    op.create_table(
        "leads",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("source", sa.String(length=50), nullable=False),
        sa.Column("url", sa.Text(), nullable=False),
        sa.Column("title", sa.String(length=300), nullable=False),
        sa.Column("asked_price", sa.Integer(), nullable=True),
        sa.Column("detected_model", sa.String(length=100), nullable=True),
        sa.Column("confidence", sa.Double(), nullable=True),
        sa.Column("image_url", sa.Text(), nullable=True),
        sa.Column("estimated_resale", sa.Integer(), nullable=True),
        sa.Column("estimated_net", sa.Integer(), nullable=True),
        sa.Column("status", sa.String(length=30), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], name=op.f("fk_leads_user_id_users")),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_leads")),
    )
    op.create_index(op.f("ix_leads_user_id"), "leads", ["user_id"], unique=False)


def downgrade() -> None:
    op.drop_table("leads")
    op.drop_table("price_references")
    op.drop_table("other_revenues")
    op.drop_table("sales")
