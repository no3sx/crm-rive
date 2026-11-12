from datetime import date

from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import ItemCondition
from app.schemas.common import Cents, ShortText


class PriceReferenceIn(BaseModel):
    """Prix relevé sur le marché pour un modèle : une annonce, ou une vente constatée."""

    brand: ShortText = Field(min_length=1)
    model: ShortText = Field(min_length=1)
    variant: ShortText | None = None
    condition: ItemCondition | None = None
    price: Cents
    source: ShortText | None = None
    observed_at: date = Field(default_factory=date.today)
    is_sold_price: bool = False


class PriceReferenceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    brand: str
    model: str
    variant: str | None
    condition: ItemCondition | None
    price: int
    source: str | None
    observed_at: date
    is_sold_price: bool


class ModelStatsOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    brand: str
    model: str
    count: int
    sold_count: int  # relevés de ventes constatées (plus fiables que les annonces)
    median: int
    min: int
    max: int
    last_observed_at: date
