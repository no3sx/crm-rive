import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.core.config import PLACEHOLDER_PASSWORD, get_config, production_problems
from app.core.db import SessionLocal
from app.routers import (
    auth,
    dashboard,
    expenses,
    items,
    lots,
    other_revenues,
    price_references,
    register,
    sales,
    settings,
    simulate,
    uploads,
)
from app.services.accounts import sync_admin_user
from app.services.errors import ConflictError, InvalidError, NotFoundError, ServiceError

logger = logging.getLogger("uvicorn.error")


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    config = get_config()
    problems = production_problems(config)
    if problems:
        # En ligne, mieux vaut ne pas démarrer que démarrer avec un secret devinable.
        raise RuntimeError("Configuration de production refusée : " + " ".join(problems))
    if not config.admin_email or not config.admin_password:
        logger.warning("Aucun compte créé : renseigne ADMIN_EMAIL et ADMIN_PASSWORD dans .env.")
    elif config.admin_password == PLACEHOLDER_PASSWORD:
        logger.warning("Aucun compte créé : remplace le mot de passe d'exemple dans .env.")
    else:
        with SessionLocal() as db:
            sync_admin_user(db, config.admin_email, config.admin_password)
    yield


_IN_PRODUCTION = get_config().environment == "production"

app = FastAPI(
    title="CRM Rive",
    lifespan=lifespan,
    # En production, la documentation interactive de l'API n'est pas exposée.
    docs_url=None if _IN_PRODUCTION else "/docs",
    redoc_url=None if _IN_PRODUCTION else "/redoc",
    openapi_url=None if _IN_PRODUCTION else "/openapi.json",
)
for router in (
    auth.router,
    items.router,
    lots.router,
    expenses.router,
    sales.router,
    dashboard.router,
    other_revenues.router,
    settings.router,
    register.router,
    price_references.router,
    simulate.router,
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


@app.exception_handler(RequestValidationError)
def validation_error_handler(_: Request, error: RequestValidationError) -> JSONResponse:
    """Données refusées par un schéma : une phrase lisible dans `detail`, le reste dans `errors`."""
    first = error.errors()[0]
    message = str(first.get("msg", ""))
    if first.get("type") == "value_error":
        # Règle écrite dans nos schémas : le message est déjà en français.
        detail = message.removeprefix("Value error, ")
    else:
        field = ".".join(str(part) for part in first.get("loc", ()) if part != "body")
        detail = f"Valeur invalide pour le champ « {field} »."
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
        content={"detail": detail, "errors": [str(item.get("msg", "")) for item in error.errors()]},
    )


@app.get("/health", tags=["technique"])
def health() -> dict[str, str]:
    return {"status": "ok"}
