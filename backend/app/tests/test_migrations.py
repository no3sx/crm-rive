from alembic import command
from sqlalchemy import Engine

from app.tests.conftest import alembic_config


def test_migrations_match_models(engine: Engine, database_url: str) -> None:
    """Échoue si un modèle a changé sans migration Alembic correspondante."""
    command.check(alembic_config(database_url))
