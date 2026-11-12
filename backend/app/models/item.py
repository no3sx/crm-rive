from datetime import date, datetime

from sqlalchemy import (
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, created_at_column, enum_type, user_fk
from app.models.enums import ItemCategory, ItemCondition, ItemStatus
from app.models.expense import Expense
from app.models.item_photo import ItemPhoto
from app.models.lot import Lot
from app.models.sale import Sale


class Item(Base):
    """Une pièce = une unité, vendue en une fois. Tous les montants sont en centimes."""

    __tablename__ = "items"
    __table_args__ = (
        # Numéro d'ordre du registre : attribué à la saisie, unique par utilisateur.
        UniqueConstraint("user_id", "register_number", name="uq_items_user_id_register_number"),
        CheckConstraint("purchase_price >= 0", name="purchase_price_positive"),
        CheckConstraint("target_price IS NULL OR target_price >= 0", name="target_price_positive"),
        CheckConstraint("listed_price IS NULL OR listed_price >= 0", name="listed_price_positive"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = user_fk()
    lot_id: Mapped[int | None] = mapped_column(ForeignKey("lots.id"), index=True)

    category: Mapped[ItemCategory] = mapped_column(enum_type(ItemCategory))
    brand: Mapped[str | None] = mapped_column(String(100))
    model: Mapped[str | None] = mapped_column(String(100))
    title: Mapped[str] = mapped_column(String(200))
    description: Mapped[str | None] = mapped_column(Text)
    condition: Mapped[ItemCondition | None] = mapped_column(enum_type(ItemCondition))
    status: Mapped[ItemStatus] = mapped_column(enum_type(ItemStatus), default=ItemStatus.ACHETE)
    location: Mapped[str | None] = mapped_column(String(100))

    purchase_date: Mapped[date] = mapped_column(Date)
    purchase_price: Mapped[int]
    purchase_channel: Mapped[str | None] = mapped_column(String(50))
    purchase_payment_method: Mapped[str | None] = mapped_column(String(50))

    target_price: Mapped[int | None]
    listed_price: Mapped[int | None]
    listed_at: Mapped[date | None] = mapped_column(Date)

    # Registre : lieu d'achat, et vendeur quand il est connu. Les justificatifs (captures de la
    # conversation) sont des `item_photos` de type « justificatif ».
    register_number: Mapped[int]
    purchase_address: Mapped[str | None] = mapped_column(Text)
    seller_name: Mapped[str | None] = mapped_column(String(200))
    seller_phone: Mapped[str | None] = mapped_column(String(30))

    # Une pièce ne se supprime pas : elle est annulée avec une mention, sa ligne de registre reste.
    cancelled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    cancellation_note: Mapped[str | None] = mapped_column(Text)

    notes: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = created_at_column()
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    lot: Mapped[Lot | None] = relationship(back_populates="items")
    photos: Mapped[list[ItemPhoto]] = relationship(order_by=(ItemPhoto.position, ItemPhoto.id))
    expenses: Mapped[list[Expense]] = relationship(order_by=(Expense.date, Expense.id))
    # Toutes les ventes de la pièce, annulées comprises : au plus une seule est active.
    sales: Mapped[list[Sale]] = relationship(back_populates="item", order_by=Sale.id)
