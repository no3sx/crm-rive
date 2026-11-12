"""Frais : rattachés à une pièce (ils entrent dans son coût de revient) ou généraux."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Expense
from app.schemas.expenses import ExpenseIn
from app.services.errors import ConflictError, NotFoundError
from app.services.items import get_item


def add_expense(db: Session, user_id: int, data: ExpenseIn, item_id: int | None = None) -> Expense:
    if item_id is not None:
        item = get_item(db, user_id, item_id)
        if item.cancelled_at is not None:
            raise ConflictError("Cette pièce est annulée : impossible d'y ajouter des frais.")
    expense = Expense(
        user_id=user_id, item_id=item_id, **data.model_dump(include=set(ExpenseIn.model_fields))
    )
    db.add(expense)
    db.commit()
    return expense


def list_expenses(
    db: Session, user_id: int, *, item_id: int | None = None, general: bool | None = None
) -> list[Expense]:
    """Frais les plus récents d'abord. `general=True` : seulement ceux sans pièce."""
    query = select(Expense).where(Expense.user_id == user_id)
    if item_id is not None:
        query = query.where(Expense.item_id == item_id)
    if general is True:
        query = query.where(Expense.item_id.is_(None))
    elif general is False:
        query = query.where(Expense.item_id.is_not(None))
    return list(db.scalars(query.order_by(Expense.date.desc(), Expense.id.desc())))


def delete_expense(db: Session, user_id: int, expense_id: int) -> None:
    expense = db.scalar(select(Expense).where(Expense.id == expense_id, Expense.user_id == user_id))
    if expense is None:
        raise NotFoundError("Ce frais n'existe pas.")
    db.delete(expense)
    db.commit()
