from datetime import date

from pydantic import BaseModel, ConfigDict

from app.models.enums import ItemStatus, UrssafFrequency


class GaugeOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    key: str
    label: str
    basis: str
    revenue: int
    limit: int
    percent_bp: int
    alert_percent: int | None
    upper_limit: int | None
    upper_exceeded: bool
    prorated: bool


class ChannelOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    channel: str
    sales_count: int
    revenue: int
    net: int
    dac7_alert: bool


class ThresholdsOut(BaseModel):
    year: int
    goods_revenue: int
    services_revenue: int
    total_revenue: int
    gauges: list[GaugeOut]
    channels: list[ChannelOut]


class UrssafReminderOut(BaseModel):
    frequency: UrssafFrequency
    period_start: date
    period_end: date
    due_date: date
    period_complete: bool
    days_left: int
    goods_revenue: int
    services_revenue: int
    estimated_goods_contributions: int
    estimated_services_contributions: int | None


class AlertOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    kind: str
    severity: str
    title: str
    message: str
    item_id: int | None


class ProjectionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    count: int
    missing: int
    revenue: int
    cost_price: int
    net: int


class DashboardOut(BaseModel):
    today: date
    # Faux sans versement libératoire : les nets sont « hors impôt sur le revenu ».
    income_tax_included: bool
    net_month: int
    net_year: int
    sales_count_year: int
    average_net_per_sale: int | None
    average_days_to_sell: int | None
    stock_value: int  # capital immobilisé : coût de revient des pièces non vendues
    stock_count: int
    # Vente prévisionnelle du stock non vendu (taux du jour, sans commission ni port)
    projection_listed: ProjectionOut
    projection_target: ProjectionOut
    items_by_status: dict[ItemStatus, int]
    thresholds: ThresholdsOut
    urssaf: UrssafReminderOut
    alerts: list[AlertOut]
