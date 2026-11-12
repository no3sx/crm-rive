from datetime import date, datetime

from sqlalchemy import CheckConstraint, Date, String
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, created_at_column, enum_type, user_fk
from app.models.enums import ActivityType


class OtherRevenue(Base):
    """Chiffre d'affaires hors revente (prestations), nécessaire au suivi des seuils."""

    __tablename__ = "other_revenues"
    __table_args__ = (CheckConstraint("amount >= 0", name="amount_positive"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = user_fk()
    date: Mapped[date] = mapped_column(Date)
    amount: Mapped[int]  # centimes
    activity_type: Mapped[ActivityType] = mapped_column(enum_type(ActivityType))
    label: Mapped[str | None] = mapped_column(String(200))
    created_at: Mapped[datetime] = created_at_column()
