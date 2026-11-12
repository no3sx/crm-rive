from fastapi import APIRouter, status

from app.core.deps import CurrentUser, DbSession
from app.schemas.other_revenues import OtherRevenueIn, OtherRevenueOut
from app.services import other_revenues

router = APIRouter(prefix="/other-revenues", tags=["prestations"])


@router.get("", response_model=list[OtherRevenueOut])
def list_other_revenues(user: CurrentUser, db: DbSession) -> list[OtherRevenueOut]:
    found = other_revenues.list_other_revenues(db, user.id)
    return [OtherRevenueOut.model_validate(revenue) for revenue in found]


@router.post("", response_model=OtherRevenueOut, status_code=status.HTTP_201_CREATED)
def add_other_revenue(payload: OtherRevenueIn, user: CurrentUser, db: DbSession) -> OtherRevenueOut:
    return OtherRevenueOut.model_validate(other_revenues.add_other_revenue(db, user.id, payload))


@router.delete("/{revenue_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_other_revenue(revenue_id: int, user: CurrentUser, db: DbSession) -> None:
    other_revenues.delete_other_revenue(db, user.id, revenue_id)
