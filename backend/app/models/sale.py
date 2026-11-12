from __future__ import annotations

from datetime import date, datetime
from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, Date, DateTime, ForeignKey, Index, String, Text, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, created_at_column, user_fk

if TYPE_CHECKING:
    from app.models.item import Item


class Sale(Base):
    """Vente d'une pièce. Montants en centimes, taux en points de base (1 pb = 0,01 %)."""

    __tablename__ = "sales"
    __table_args__ = (
        # Une seule vente active par pièce ; les ventes annulées sont conservées.
        Index(
            "uq_sales_item_id_active",
            "item_id",
            unique=True,
            postgresql_where=text("cancelled_at IS NULL"),
        ),
        CheckConstraint("sale_price >= 0", name="sale_price_positive"),
        CheckConstraint("shipping_charged >= 0", name="shipping_charged_positive"),
        CheckConstraint("platform_fees >= 0", name="platform_fees_positive"),
        CheckConstraint("shipping_cost >= 0", name="shipping_cost_positive"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = user_fk()
    item_id: Mapped[int] = mapped_column(ForeignKey("items.id"), index=True)
    sale_date: Mapped[date] = mapped_column(Date)

    sale_price: Mapped[int]  # prix de l'objet, hors port
    shipping_charged: Mapped[int] = mapped_column(default=0)  # port facturé à l'acheteur
    platform_fees: Mapped[int] = mapped_column(default=0)  # commission de la plateforme
    shipping_cost: Mapped[int] = mapped_column(default=0)  # payé au transporteur

    channel: Mapped[str] = mapped_column(String(50))
    payment_method: Mapped[str | None] = mapped_column(String(50))
    buyer_name: Mapped[str | None] = mapped_column(String(200))

    # Taux figés à l'enregistrement : modifier les réglages ne recalcule pas l'historique.
    rate_social_bp: Mapped[int]
    rate_income_tax_bp: Mapped[int]
    rate_training_bp: Mapped[int]

    # Annulation : la vente sort du CA mais reste en base.
    cancelled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    cancellation_note: Mapped[str | None] = mapped_column(Text)

    created_at: Mapped[datetime] = created_at_column()

    item: Mapped[Item] = relationship(back_populates="sales")
