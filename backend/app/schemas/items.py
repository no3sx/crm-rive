from datetime import date, datetime
from typing import Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.models.enums import ItemCategory, ItemCondition, ItemStatus, PhotoKind
from app.schemas.common import Cents, LongText, ShortText
from app.schemas.expenses import ExpenseOut
from app.schemas.sales import SaleOut


class ItemDescription(BaseModel):
    """Champs descriptifs communs à la création d'une pièce seule ou dans un lot."""

    title: ShortText = Field(min_length=1)
    category: ItemCategory = ItemCategory.FURNITURE
    brand: ShortText | None = None
    model: ShortText | None = None
    description: LongText | None = None
    condition: ItemCondition | None = None
    location: ShortText | None = None
    target_price: Cents | None = None
    notes: LongText | None = None


class PurchaseInfo(BaseModel):
    """Informations d'achat, reprises dans le registre. Tout est facultatif sauf la date."""

    purchase_date: date = Field(default_factory=date.today)
    purchase_channel: ShortText | None = None
    purchase_payment_method: ShortText | None = None
    purchase_address: LongText | None = None
    seller_name: ShortText | None = None
    seller_phone: ShortText | None = None


class ItemCreate(ItemDescription, PurchaseInfo):
    purchase_price: Cents
    status: ItemStatus = ItemStatus.ACHETE
    listed_price: Cents | None = None
    listed_at: date | None = None


class ItemUpdate(BaseModel):
    """Modification partielle : seuls les champs envoyés sont changés."""

    title: ShortText | None = Field(default=None, min_length=1)
    category: ItemCategory | None = None
    brand: ShortText | None = None
    model: ShortText | None = None
    description: LongText | None = None
    condition: ItemCondition | None = None
    status: ItemStatus | None = None
    location: ShortText | None = None
    purchase_date: date | None = None
    purchase_price: Cents | None = None
    purchase_channel: ShortText | None = None
    purchase_payment_method: ShortText | None = None
    purchase_address: LongText | None = None
    seller_name: ShortText | None = None
    seller_phone: ShortText | None = None
    target_price: Cents | None = None
    listed_price: Cents | None = None
    listed_at: date | None = None
    notes: LongText | None = None

    @model_validator(mode="after")
    def required_fields_cannot_be_emptied(self) -> Self:
        for name in ("title", "category", "status", "purchase_date", "purchase_price"):
            if name in self.model_fields_set and getattr(self, name) is None:
                raise ValueError(f"Le champ {name} ne peut pas être vide.")
        return self


class ItemCancel(BaseModel):
    note: LongText = Field(min_length=1)


class PhotoOut(BaseModel):
    id: int
    kind: PhotoKind
    url: str
    position: int


class ItemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    register_number: int
    lot_id: int | None
    category: ItemCategory
    title: str
    brand: str | None
    model: str | None
    description: str | None
    condition: ItemCondition | None
    status: ItemStatus
    location: str | None
    purchase_date: date
    purchase_price: int
    purchase_channel: str | None
    purchase_payment_method: str | None
    purchase_address: str | None
    seller_name: str | None
    seller_phone: str | None
    target_price: int | None
    listed_price: int | None
    listed_at: date | None
    notes: str | None
    cancelled_at: datetime | None
    cancellation_note: str | None
    created_at: datetime
    updated_at: datetime

    # Valeurs calculées par les services
    cover_photo_url: str | None
    expenses_total: int
    cost_price: int
    days_in_stock: int


class LotPiece(BaseModel):
    """Pièce d'un lot, vue depuis une autre pièce du même lot."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    register_number: int
    title: str
    purchase_price: int
    cancelled_at: datetime | None


class LotSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    label: str | None
    total_price: int
    purchase_date: date
    items: list[LotPiece]


class ItemDetailOut(ItemOut):
    photos: list[PhotoOut]
    expenses: list[ExpenseOut]
    lot: LotSummary | None
    # Historique des ventes de la pièce, annulées comprises, de la plus ancienne à la plus récente.
    sales: list[SaleOut]
