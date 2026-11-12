from datetime import date
from typing import Annotated, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.models.enums import UrssafFrequency
from app.schemas.common import Cents, ShortText

# Taux en points de base : 0 à 100 %.
RateBp = Annotated[int, Field(ge=0, le=10_000)]


class SettingsBody(BaseModel):
    """Réglages fiscaux. Taux en points de base (12,3 % = 1230), montants en centimes."""

    model_config = ConfigDict(from_attributes=True)

    business_name: ShortText | None = None
    business_siret: ShortText | None = Field(default=None, max_length=20)

    rate_social_goods_bp: RateBp
    rate_income_tax_goods_bp: RateBp
    rate_training_goods_bp: RateBp
    rate_social_bnc_bp: RateBp | None
    rate_income_tax_bnc_bp: RateBp
    income_tax_withholding_enabled: bool

    acre_end_date: date | None
    acre_rate_social_goods_bp: RateBp | None
    acre_rate_social_bnc_bp: RateBp | None

    vat_threshold_goods: Cents
    vat_threshold_goods_upper: Cents
    vat_threshold_services: Cents
    vat_threshold_services_upper: Cents
    micro_ceiling_goods: Cents
    micro_ceiling_services: Cents
    activity_start_date: date | None

    threshold_alert_percents: list[Annotated[int, Field(ge=1, le=100)]] = Field(max_length=10)
    dac7_amount_threshold: Cents
    dac7_sales_count_threshold: Annotated[int, Field(ge=1, le=100_000)]
    stock_alert_days: list[Annotated[int, Field(ge=1, le=3650)]] = Field(max_length=10)
    min_net_target: Cents

    urssaf_frequency: UrssafFrequency


class SettingsUpdate(SettingsBody):
    @model_validator(mode="after")
    def check_consistency(self) -> Self:
        for name, label in (
            ("threshold_alert_percents", "Paliers des seuils"),
            ("stock_alert_days", "Paliers du stock"),
        ):
            values = getattr(self, name)
            if values != sorted(set(values)):
                raise ValueError(f"{label} : les valeurs doivent être croissantes, sans doublon.")
        for lower, upper in (
            ("vat_threshold_goods", "vat_threshold_goods_upper"),
            ("vat_threshold_services", "vat_threshold_services_upper"),
        ):
            if getattr(self, upper) < getattr(self, lower):
                raise ValueError("Un seuil majoré de TVA ne peut pas être inférieur au seuil.")
        return self


class SettingsOut(SettingsBody):
    pass
