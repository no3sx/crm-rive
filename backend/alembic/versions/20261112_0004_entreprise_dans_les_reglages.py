"""Réglages : nom et SIRET de l'entreprise (en-tête du registre)

Revision ID: 0004
Revises: 0003
Create Date: 2026-11-12
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0004"
down_revision: str | None = "0003"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("settings", sa.Column("business_name", sa.String(length=200), nullable=True))
    op.add_column("settings", sa.Column("business_siret", sa.String(length=20), nullable=True))


def downgrade() -> None:
    op.drop_column("settings", "business_siret")
    op.drop_column("settings", "business_name")
