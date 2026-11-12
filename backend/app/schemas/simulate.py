from datetime import date
from typing import Self

from pydantic import BaseModel, model_validator

from app.schemas.common import Cents, ShortText
from app.schemas.price_references import ModelStatsOut
from app.schemas.sales import LeviesOut


class SimulateIn(BaseModel):
    """Simulation de vente.

    Avant achat : `purchase_price` et `estimated_expenses` saisis. Pour une pièce en stock :
    `item_id`, et le prix d'achat et les frais sont lus sur la pièce.
    """

    item_id: int | None = None
    purchase_price: Cents | None = None
    estimated_expenses: Cents = 0
    resale_price: Cents
    shipping_charged: Cents = 0
    platform_fees: Cents = 0
    shipping_cost: Cents = 0
    sale_date: date | None = None  # date de vente envisagée : choisit les taux (ACRE)
    brand: ShortText | None = None
    model: ShortText | None = None

    @model_validator(mode="after")
    def purchase_price_or_item(self) -> Self:
        if (self.item_id is None) == (self.purchase_price is None):
            raise ValueError("Indique soit une pièce du stock, soit un prix d'achat.")
        return self


class SimulateOut(BaseModel):
    purchase_price: int
    expenses_total: int
    revenue: int
    levies: LeviesOut
    rate_social_bp: int
    rate_income_tax_bp: int
    rate_training_bp: int
    income_tax_included: bool
    cost_price: int
    platform_fees: int
    shipping_cost: int
    net: int
    net_margin_bp: int | None
    yield_bp: int | None
    min_net_target: int
    # Prix d'achat maximum pour garder `min_net_target` de net ; None si hors d'atteinte.
    max_purchase_price: int | None
    # Prix de vente minimum pour un net nul (sans port facturé), None si impossible.
    break_even_price: int | None
    reference: ModelStatsOut | None
