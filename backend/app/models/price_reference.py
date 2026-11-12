from datetime import date, datetime

from sqlalchemy import CheckConstraint, Date, Index, String
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, created_at_column, enum_type, user_fk
from app.models.enums import ItemCondition


class PriceReference(Base):
    """Prix de marché relevé pour un modèle (annonce ou vente constatée)."""

    __tablename__ = "price_references"
    __table_args__ = (
        Index("ix_price_references_brand_model", "user_id", "brand", "model"),
        CheckConstraint("price >= 0", name="price_positive"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = user_fk()
    brand: Mapped[str] = mapped_column(String(100))
    model: Mapped[str] = mapped_column(String(100))
    variant: Mapped[str | None] = mapped_column(String(100))
    condition: Mapped[ItemCondition | None] = mapped_column(enum_type(ItemCondition))
    price: Mapped[int]  # centimes
    source: Mapped[str | None] = mapped_column(String(100))
    observed_at: Mapped[date] = mapped_column(Date)
    is_sold_price: Mapped[bool] = mapped_column(default=False)
    created_at: Mapped[datetime] = created_at_column()
