from datetime import date as Date

from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import ActivityType
from app.schemas.common import Cents, ShortText


class OtherRevenueIn(BaseModel):
    """Chiffre d'affaires hors revente (prestations), compté dans les seuils."""

    date: Date = Field(default_factory=Date.today)
    amount: Cents
    activity_type: ActivityType = ActivityType.SERVICES_BNC
    label: ShortText | None = None


class OtherRevenueOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    date: Date
    amount: int
    activity_type: ActivityType
    label: str | None
