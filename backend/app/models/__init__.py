"""Importe tous les modèles pour qu'Alembic les voie dans Base.metadata."""

from app.models.base import Base
from app.models.user import User

__all__ = ["Base", "User"]
