from fastapi import APIRouter, status

from app.core.deps import CurrentUser, DbSession
from app.schemas.expenses import ExpenseOut, GeneralExpenseIn
from app.services import expenses

router = APIRouter(prefix="/expenses", tags=["frais"])


@router.get("", response_model=list[ExpenseOut])
def list_expenses(
    user: CurrentUser, db: DbSession, item_id: int | None = None, general: bool | None = None
) -> list[ExpenseOut]:
    found = expenses.list_expenses(db, user.id, item_id=item_id, general=general)
    return [ExpenseOut.model_validate(expense) for expense in found]


@router.post("", response_model=ExpenseOut, status_code=status.HTTP_201_CREATED)
def add_expense(payload: GeneralExpenseIn, user: CurrentUser, db: DbSession) -> ExpenseOut:
    return ExpenseOut.model_validate(expenses.add_expense(db, user.id, payload, payload.item_id))


@router.delete("/{expense_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_expense(expense_id: int, user: CurrentUser, db: DbSession) -> None:
    expenses.delete_expense(db, user.id, expense_id)
