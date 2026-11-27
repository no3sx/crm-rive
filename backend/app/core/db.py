"""Connexion à PostgreSQL et session SQLAlchemy par requête."""

from collections.abc import Iterator

from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import NullPool

from app.core.config import AppConfig, get_config


def make_engine(config: AppConfig) -> Engine:
    if config.vercel:
        # Fonctions éphémères : une connexion par requête, via le pool de l'hébergeur de la
        # base, sans requêtes préparées (incompatibles avec ce type de pool).
        return create_engine(
            config.database_url, poolclass=NullPool, connect_args={"prepare_threshold": None}
        )
    return create_engine(config.database_url, pool_pre_ping=True)


engine = make_engine(get_config())
SessionLocal = sessionmaker(engine, expire_on_commit=False)


def get_db() -> Iterator[Session]:
    with SessionLocal() as session:
        yield session
