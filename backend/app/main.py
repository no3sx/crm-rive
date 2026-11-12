import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.core.config import PLACEHOLDER_PASSWORD, get_config
from app.core.db import SessionLocal
from app.routers import auth
from app.services.accounts import sync_admin_user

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
app.include_router(auth.router)


@app.get("/health", tags=["technique"])
def health() -> dict[str, str]:
    return {"status": "ok"}
