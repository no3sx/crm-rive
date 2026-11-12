import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse

from app.core.config import PLACEHOLDER_PASSWORD, get_config
from app.core.db import SessionLocal
from app.routers import auth, expenses, items, lots, sales, uploads
from app.services.accounts import sync_admin_user
from app.services.errors import ConflictError, InvalidError, NotFoundError, ServiceError

logger = logging.getLogger("uvicorn.error")


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    config = get_config()
    if not config.admin_email or not config.admin_password:
        logger.warning("Aucun compte créé : renseigne ADMIN_EMAIL et ADMIN_PASSWORD dans .env.")
    elif config.admin_password == PLACEHOLDER_PASSWORD:
        logger.warning("Aucun compte créé : remplace le mot de passe d'exemple dans .env.")
    else:
        with SessionLocal() as db:
            sync_admin_user(db, config.admin_email, config.admin_password)
    yield


app = FastAPI(title="CRM Rive", lifespan=lifespan)
for router in (
    auth.router,
    items.router,
    lots.router,
    expenses.router,
    sales.router,
    uploads.router,
):
    app.include_router(router)

_ERROR_STATUS = {
    NotFoundError: status.HTTP_404_NOT_FOUND,
    ConflictError: status.HTTP_409_CONFLICT,
    InvalidError: status.HTTP_422_UNPROCESSABLE_CONTENT,
}


@app.exception_handler(ServiceError)
def service_error_handler(_: Request, error: ServiceError) -> JSONResponse:
    """Erreurs métier des services : le message est affiché tel quel à l'utilisateur."""
    code = _ERROR_STATUS.get(type(error), status.HTTP_400_BAD_REQUEST)
    return JSONResponse(status_code=code, content={"detail": str(error)})


@app.get("/health", tags=["technique"])
def health() -> dict[str, str]:
    return {"status": "ok"}
