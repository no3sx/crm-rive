from fastapi import APIRouter, status

from app.core.deps import CurrentUser, DbSession
from app.schemas.lots import LotCreate, LotOut, LotPricesUpdate
from app.services import lots
from app.services.item_views import lot_out

router = APIRouter(prefix="/lots", tags=["lots"])


@router.post("", response_model=LotOut, status_code=status.HTTP_201_CREATED)
def create_lot(payload: LotCreate, user: CurrentUser, db: DbSession) -> LotOut:
    return lot_out(lots.create_lot(db, user.id, payload))


@router.get("/{lot_id}", response_model=LotOut)
def get_lot(lot_id: int, user: CurrentUser, db: DbSession) -> LotOut:
    return lot_out(lots.get_lot(db, user.id, lot_id))


@router.put("/{lot_id}/prices", response_model=LotOut)
def update_lot_prices(
    lot_id: int, payload: LotPricesUpdate, user: CurrentUser, db: DbSession
) -> LotOut:
    return lot_out(lots.update_lot_prices(db, user.id, lot_id, payload.prices))
