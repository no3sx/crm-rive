"""Base déclarative commune à tous les modèles, et colonnes partagées."""

from datetime import datetime
from enum import StrEnum

from sqlalchemy import DateTime, Enum, ForeignKey, MetaData, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

# Noms de contraintes explicites : migrations Alembic stables et lisibles.
NAMING_CONVENTION = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}


class Base(DeclarativeBase):
    metadata = MetaData(naming_convention=NAMING_CONVENTION)


def user_fk() -> Mapped[int]:
    """Colonne `user_id` : sur toutes les tables métier (préparation multi-utilisateurs)."""
    return mapped_column(ForeignKey("users.id"), index=True)


def created_at_column() -> Mapped[datetime]:
    return mapped_column(DateTime(timezone=True), server_default=func.now())


def enum_type(enum_class: type[StrEnum]) -> Enum:
    """Énumération stockée en texte (pas de type ENUM PostgreSQL : ajouter une valeur reste simple).

    La valeur est validée par SQLAlchemy à l'écriture.
    """
    return Enum(
        enum_class,
        native_enum=False,
        length=30,
        validate_strings=True,
        values_callable=lambda members: [member.value for member in members],
    )
