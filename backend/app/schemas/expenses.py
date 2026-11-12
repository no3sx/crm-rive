from datetime import date as Date

from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import ExpenseType
from app.schemas.common import Cents, LongText


class ExpenseIn(BaseModel):
    """Frais rattaché à une pièce (route /items/{id}/expenses)."""

    type: ExpenseType
    amount: Cents
    date: Date = Field(default_factory=Date.today)
    note: LongText | None = None


class GeneralExpenseIn(ExpenseIn):
    """Frais créé par /expenses : général si `item_id` est vide."""

    item_id: int | None = None


class ExpenseOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    item_id: int | None
    type: ExpenseType
    amount: int
    date: Date
    note: str | None
