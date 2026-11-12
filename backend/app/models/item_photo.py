from datetime import datetime

from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, created_at_column, enum_type, user_fk
from app.models.enums import PhotoKind


class ItemPhoto(Base):
    """Photo d'une pièce ou justificatif d'achat. `path` est relatif au dossier de stockage."""

    __tablename__ = "item_photos"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = user_fk()
    item_id: Mapped[int] = mapped_column(ForeignKey("items.id"), index=True)
    kind: Mapped[PhotoKind] = mapped_column(enum_type(PhotoKind), default=PhotoKind.PIECE)
    path: Mapped[str] = mapped_column(String(500))
    position: Mapped[int] = mapped_column(default=0)
    created_at: Mapped[datetime] = created_at_column()
