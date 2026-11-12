from fastapi import APIRouter

from app.core.deps import CurrentUser, DbSession
from app.schemas.settings import SettingsOut, SettingsUpdate
from app.services.settings import ensure_settings, update_settings

router = APIRouter(prefix="/settings", tags=["réglages"])


@router.get("", response_model=SettingsOut)
def get_settings(user: CurrentUser, db: DbSession) -> SettingsOut:
    return SettingsOut.model_validate(ensure_settings(db, user.id))


@router.put("", response_model=SettingsOut)
def put_settings(payload: SettingsUpdate, user: CurrentUser, db: DbSession) -> SettingsOut:
    return SettingsOut.model_validate(update_settings(db, user.id, payload.model_dump()))
