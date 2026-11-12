from fastapi import APIRouter

from app.core.deps import CurrentUser, DbSession
from app.schemas.dashboard import DashboardOut, ThresholdsOut
from app.services.dashboard import build_dashboard, build_thresholds

router = APIRouter(prefix="/dashboard", tags=["tableau de bord"])


@router.get("", response_model=DashboardOut)
def get_dashboard(user: CurrentUser, db: DbSession) -> DashboardOut:
    return build_dashboard(db, user.id)


@router.get("/thresholds", response_model=ThresholdsOut)
def get_thresholds(user: CurrentUser, db: DbSession) -> ThresholdsOut:
    return build_thresholds(db, user.id)
