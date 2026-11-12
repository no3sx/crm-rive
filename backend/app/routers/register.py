from datetime import date
from typing import Annotated

from fastapi import APIRouter, Query, Response

from app.core.deps import CurrentUser, DbSession
from app.schemas.register import RegisterOut
from app.services.register import build_register
from app.services.register_export import register_to_csv, register_to_pdf

router = APIRouter(prefix="/register", tags=["registre"])

DateFrom = Annotated[date | None, Query(alias="from")]
DateTo = Annotated[date | None, Query(alias="to")]


@router.get("", response_model=RegisterOut)
def get_register(
    user: CurrentUser, db: DbSession, date_from: DateFrom = None, date_to: DateTo = None
) -> RegisterOut:
    return build_register(db, user.id, date_from=date_from, date_to=date_to)


@router.get("/export.csv")
def export_csv(
    user: CurrentUser, db: DbSession, date_from: DateFrom = None, date_to: DateTo = None
) -> Response:
    register = build_register(db, user.id, date_from=date_from, date_to=date_to)
    return Response(
        content=register_to_csv(register),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="registre.csv"'},
    )


@router.get("/export.pdf")
def export_pdf(
    user: CurrentUser, db: DbSession, date_from: DateFrom = None, date_to: DateTo = None
) -> Response:
    register = build_register(db, user.id, date_from=date_from, date_to=date_to)
    return Response(
        content=register_to_pdf(register, date.today()),
        media_type="application/pdf",
        headers={"Content-Disposition": 'attachment; filename="registre.pdf"'},
    )
