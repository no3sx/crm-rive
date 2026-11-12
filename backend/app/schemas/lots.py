from datetime import date
from typing import Self

from pydantic import BaseModel, Field, model_validator

from app.schemas.common import Cents, LongText, ShortText
from app.schemas.items import ItemDescription, ItemOut, PurchaseInfo


class LotItemIn(ItemDescription):
    # Vide sur toutes les pièces : le prix du lot est réparti à parts égales.
    purchase_price: Cents | None = None


class LotCreate(PurchaseInfo):
    """Achat groupé : les informations d'achat sont recopiées sur chaque pièce."""

    label: ShortText | None = None
    total_price: Cents
    notes: LongText | None = None
    items: list[LotItemIn] = Field(min_length=2, max_length=100)

    @model_validator(mode="after")
    def prices_are_all_set_or_all_empty(self) -> Self:
        priced = [item for item in self.items if item.purchase_price is not None]
        if priced and len(priced) != len(self.items):
            raise ValueError(
                "Indique le prix de chaque pièce, ou d'aucune pour une répartition à parts égales."
            )
        return self


class LotPriceIn(BaseModel):
    item_id: int
    purchase_price: Cents


class LotPricesUpdate(BaseModel):
    prices: list[LotPriceIn] = Field(min_length=1)


class LotOut(BaseModel):
    id: int
    label: str | None
    total_price: int
    purchase_date: date
    seller_name: str | None
    seller_phone: str | None
    purchase_address: str | None
    notes: str | None
    items: list[ItemOut]
