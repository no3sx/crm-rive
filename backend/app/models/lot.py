from __future__ import annotations

from datetime import date, datetime
from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, Date, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, created_at_column, user_fk

if TYPE_CHECKING:
    from app.models.item import Item


class Lot(Base):
    """Achat groupé : le prix total est réparti entre les pièces (`items.lot_id`)."""

    __tablename__ = "lots"
    __table_args__ = (CheckConstraint("total_price >= 0", name="total_price_positive"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = user_fk()
    label: Mapped[str | None] = mapped_column(String(200))
    total_price: Mapped[int]  # centimes
    purchase_date: Mapped[date] = mapped_column(Date)
    seller_name: Mapped[str | None] = mapped_column(String(200))
    seller_phone: Mapped[str | None] = mapped_column(String(30))
    purchase_address: Mapped[str | None] = mapped_column(Text)
    notes: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = created_at_column()

    items: Mapped[list[Item]] = relationship(back_populates="lot", order_by="Item.register_number")
