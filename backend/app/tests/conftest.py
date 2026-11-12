"""Fixtures pytest : base PostgreSQL de test, construite avec les migrations Alembic.

Chaque test tourne dans une transaction annulée à la fin : les tests sont isolés entre eux.
"""

import os
from collections.abc import Iterator
from pathlib import Path

os.environ.setdefault("JWT_SECRET", "secret-de-test-uniquement-0123456789abcdef")

import pytest
from alembic import command
from alembic.config import Config as AlembicConfig
from fastapi.testclient import TestClient
from sqlalchemy import Engine, create_engine, make_url, text
from sqlalchemy.orm import Session

from app.core.config import get_config
from app.core.db import get_db
from app.core.security import create_access_token, hash_password
from app.main import app
from app.models.user import User
from app.services.accounts import sync_admin_user
from app.services.login_guard import login_guard
from app.services.storage import LocalStorage, get_storage

BACKEND_DIR = Path(__file__).resolve().parents[2]
TEST_EMAIL = "test@example.com"
TEST_PASSWORD = "mot-de-passe-de-test"


def _test_database_url() -> str:
    config = get_config()
    url = config.test_database_url or f"{config.database_url}_test"
    # Garde-fou : le schéma de cette base est effacé à chaque session de tests.
    assert make_url(url).database.endswith("_test"), "La base de test doit finir par _test"
    return url


def _ensure_database(url: str) -> None:
    target = make_url(url)
    admin_engine = create_engine(target.set(database="postgres"), isolation_level="AUTOCOMMIT")
    with admin_engine.connect() as conn:
        exists = conn.scalar(
            text("SELECT 1 FROM pg_database WHERE datname = :name"), {"name": target.database}
        )
        if not exists:
            conn.execute(text(f'CREATE DATABASE "{target.database}"'))
    admin_engine.dispose()


def alembic_config(url: str) -> AlembicConfig:
    config = AlembicConfig(str(BACKEND_DIR / "alembic.ini"))
    config.set_main_option("sqlalchemy.url", url)
    return config


@pytest.fixture(scope="session")
def database_url() -> str:
    url = _test_database_url()
    _ensure_database(url)
    return url


@pytest.fixture(scope="session")
def engine(database_url: str) -> Iterator[Engine]:
    engine = create_engine(database_url)
    with engine.begin() as conn:
        conn.execute(text("DROP SCHEMA IF EXISTS public CASCADE"))
        conn.execute(text("CREATE SCHEMA public"))
    command.upgrade(alembic_config(database_url), "head")
    yield engine
    engine.dispose()


@pytest.fixture
def db(engine: Engine) -> Iterator[Session]:
    connection = engine.connect()
    transaction = connection.begin()
    session = Session(
        bind=connection, join_transaction_mode="create_savepoint", expire_on_commit=False
    )
    yield session
    session.close()
    transaction.rollback()
    connection.close()


@pytest.fixture(autouse=True)
def _fresh_login_guard() -> Iterator[None]:
    """Les essais ratés d'un test ne doivent pas bloquer la connexion du suivant."""
    login_guard.reset()
    yield
    login_guard.reset()


@pytest.fixture
def storage(tmp_path: Path) -> LocalStorage:
    """Les photos des tests vont dans un dossier temporaire, jamais dans le vrai dossier."""
    return LocalStorage(tmp_path / "uploads")


@pytest.fixture
def client(db: Session, storage: LocalStorage) -> Iterator[TestClient]:
    app.dependency_overrides[get_db] = lambda: db
    app.dependency_overrides[get_storage] = lambda: storage
    yield TestClient(app)
    app.dependency_overrides.clear()


@pytest.fixture
def user(db: Session) -> User:
    return sync_admin_user(db, TEST_EMAIL, TEST_PASSWORD)


@pytest.fixture
def auth_headers(client: TestClient, user: User) -> dict[str, str]:
    response = client.post("/auth/login", json={"email": TEST_EMAIL, "password": TEST_PASSWORD})
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


@pytest.fixture
def other_user_headers(db: Session) -> dict[str, str]:
    """Un second compte, pour vérifier que les données sont cloisonnées par utilisateur."""
    other = User(email="autre@example.com", password_hash=hash_password("autre-mot-de-passe"))
    db.add(other)
    db.commit()
    return {"Authorization": f"Bearer {create_access_token(other.id)}"}
