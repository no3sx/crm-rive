from datetime import datetime

from sqlalchemy import String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, created_at_column, enum_type, user_fk
from app.models.enums import LeadStatus


class Lead(Base):
    """Annonce détectée par le bot. Table créée dès la V1, alimentée seulement en V2."""

    __tablename__ = "leads"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = user_fk()
    source: Mapped[str] = mapped_column(String(50))
    url: Mapped[str] = mapped_column(Text)
    title: Mapped[str] = mapped_column(String(300))
    asked_price: Mapped[int | None]  # centimes
    detected_model: Mapped[str | None] = mapped_column(String(100))
    confidence: Mapped[float | None]  # entre 0 et 1
    image_url: Mapped[str | None] = mapped_column(Text)
    estimated_resale: Mapped[int | None]  # centimes
    estimated_net: Mapped[int | None]  # centimes
    status: Mapped[LeadStatus] = mapped_column(enum_type(LeadStatus), default=LeadStatus.NOUVEAU)
    created_at: Mapped[datetime] = created_at_column()
