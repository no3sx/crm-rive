"""Importe tous les modèles pour qu'Alembic les voie dans Base.metadata."""

from app.models.base import Base
from app.models.expense import Expense
from app.models.item import Item
from app.models.item_photo import ItemPhoto
from app.models.lead import Lead
from app.models.lot import Lot
from app.models.other_revenue import OtherRevenue
from app.models.price_reference import PriceReference
from app.models.sale import Sale
from app.models.settings import Settings
from app.models.stored_file import StoredFile
from app.models.user import User

__all__ = [
    "Base",
    "Expense",
    "Item",
    "ItemPhoto",
    "Lead",
    "Lot",
    "OtherRevenue",
    "PriceReference",
    "Sale",
    "Settings",
    "StoredFile",
    "User",
]
