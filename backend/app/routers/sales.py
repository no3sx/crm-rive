from datetime import date
from typing import Annotated

from fastapi import APIRouter, Query, Response, status

from app.core.deps import CurrentUser, DbSession
from app.schemas.sales import SaleCancel, SaleIn, SaleOut, SalesListOut
from app.services import sales
from app.services.sale_views import sale_out, sales_list_out
from app.services.sales_csv import sales_to_csv

router = APIRouter(tags=["ventes"])

DateFrom = Annotated[date | None, Query(alias="from")]
DateTo = Annotated[date | None, Query(alias="to")]


@router.post("/items/{item_id}/sell", response_model=SaleOut, status_code=status.HTTP_201_CREATED)
def sell_item(item_id: int, payload: SaleIn, user: CurrentUser, db: DbSession) -> SaleOut:
    return sale_out(sales.sell_item(db, user.id, item_id, payload))


@router.get("/sales", response_model=SalesListOut)
def list_sales(
    user: CurrentUser,
    db: DbSession,
    date_from: DateFrom = None,
    date_to: DateTo = None,
    channel: str | None = None,
) -> SalesListOut:
    found = sales.list_sales(db, user.id, date_from=date_from, date_to=date_to, channel=channel)
    return sales_list_out(
        db,
        user.id,
        found,
        date_from=date_from,
        date_to=date_to,
        with_general_expenses=not channel,
    )


@router.delete("/sales/{sale_id}", response_model=SaleOut)
def cancel_sale(
    sale_id: int, user: CurrentUser, db: DbSession, payload: SaleCancel | None = None
) -> SaleOut:
    """Annulation : la vente est conservée, sort du CA, et la pièce repasse « en vente »."""
    note = payload.note if payload else None
    return sale_out(sales.cancel_sale(db, user.id, sale_id, note))


@router.get("/export/sales.csv")
def export_sales_csv(
    user: CurrentUser,
    db: DbSession,
    date_from: DateFrom = None,
    date_to: DateTo = None,
    channel: str | None = None,
) -> Response:
    found = sales.list_sales(db, user.id, date_from=date_from, date_to=date_to, channel=channel)
    return Response(
        content=sales_to_csv([sale_out(sale) for sale in found]),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="ventes.csv"'},
    )
