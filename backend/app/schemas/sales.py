from datetime import date, datetime

from pydantic import BaseModel, Field

from app.schemas.common import Cents, LongText, ShortText


class SaleIn(BaseModel):
    """Vente d'une pièce. `sale_price` est le prix de l'objet, hors port."""

    sale_price: Cents
    sale_date: date = Field(default_factory=date.today)
    channel: ShortText = Field(min_length=1)
    shipping_charged: Cents = 0  # port facturé à l'acheteur
    platform_fees: Cents = 0  # commission de la plateforme
    shipping_cost: Cents = 0  # payé au transporteur
    payment_method: ShortText | None = None
    buyer_name: ShortText | None = None


class SaleCancel(BaseModel):
    note: LongText | None = None


class LeviesOut(BaseModel):
    social: int
    income_tax: int
    training: int
    total: int


class SaleOut(BaseModel):
    id: int
    item_id: int
    sale_date: date
    sale_price: int
    shipping_charged: int
    platform_fees: int
    shipping_cost: int
    channel: str
    payment_method: str | None
    buyer_name: str | None
    cancelled_at: datetime | None
    cancellation_note: str | None

    # Taux figés à l'enregistrement de la vente (points de base)
    rate_social_bp: int
    rate_income_tax_bp: int
    rate_training_bp: int

    # Pièce vendue
    item_title: str
    item_register_number: int
    item_cover_photo_url: str | None
    purchase_date: date
    purchase_price: int
    expenses_total: int

    # Valeurs calculées par services/margin.py
    revenue: int
    levies: LeviesOut
    cost_price: int
    net: int
    net_margin_bp: int | None
    yield_bp: int | None
    days_in_stock: int | None
    # Faux sans versement libératoire : le net est alors « hors impôt sur le revenu ».
    income_tax_included: bool


class MonthTotalsOut(BaseModel):
    month: str  # AAAA-MM
    sales_count: int
    revenue: int
    levies: int
    sales_net: int
    general_expenses: int
    net: int  # net des ventes − frais généraux du mois


class SalesListOut(BaseModel):
    sales: list[SaleOut]
    months: list[MonthTotalsOut]
