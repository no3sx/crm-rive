from datetime import datetime

from sqlalchemy import LargeBinary, String
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, created_at_column


class StoredFile(Base):
    """Contenu d'un fichier (photo) quand le stockage se fait en base (hébergement sans disque).

    Table technique, l'équivalent d'un disque : l'accès passe toujours par `item_photos`, qui
    porte le `user_id` et la clé du fichier.
    """

    __tablename__ = "stored_files"

    key: Mapped[str] = mapped_column(String(500), primary_key=True)
    data: Mapped[bytes] = mapped_column(LargeBinary)
    created_at: Mapped[datetime] = created_at_column()
