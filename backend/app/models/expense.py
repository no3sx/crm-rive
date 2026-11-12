from datetime import date, datetime

from sqlalchemy import CheckConstraint, Date, ForeignKey, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, created_at_column, enum_type, user_fk
from app.models.enums import ExpenseType


class Expense(Base):
    """Frais rattaché à une pièce, ou frais général quand `item_id` est vide."""

    __tablename__ = "expenses"
    __table_args__ = (CheckConstraint("amount >= 0", name="amount_positive"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = user_fk()
    item_id: Mapped[int | None] = mapped_column(ForeignKey("items.id"), index=True)
    type: Mapped[ExpenseType] = mapped_column(enum_type(ExpenseType))
    amount: Mapped[int]  # centimes
    date: Mapped[date] = mapped_column(Date)
    note: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = created_at_column()
