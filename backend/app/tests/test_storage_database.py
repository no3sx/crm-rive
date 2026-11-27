"""Hébergement sans disque (Vercel) : photos en base, adresse du visiteur, URL de la base."""

from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import AppConfig
from app.main import app
from app.models import StoredFile
from app.services.login_guard import client_address
from app.services.storage import DatabaseStorage, content_type, get_storage
from app.tests.test_items import create
from app.tests.test_photos import JPEG, PNG, upload

Headers = dict[str, str]


@pytest.fixture
def db_storage_client(client: TestClient, db: Session) -> Iterator[TestClient]:
    app.dependency_overrides[get_storage] = lambda: DatabaseStorage(db)
    yield client


def count_files(db: Session) -> int:
    return db.scalar(select(func.count()).select_from(StoredFile))


def test_photo_round_trip_in_database(
    db_storage_client: TestClient, auth_headers: Headers, db: Session
) -> None:
    item = create(db_storage_client, auth_headers)

    photo = upload(db_storage_client, auth_headers, item["id"], PNG).json()
    served = db_storage_client.get(photo["url"])

    assert served.status_code == 200
    assert served.content == PNG
    assert served.headers["content-type"] == "image/png"
    assert count_files(db) == 1
    path = photo["url"].split("?")[0]
    assert db_storage_client.get(path).status_code == 404  # signature toujours exigée


def test_deleting_a_photo_removes_its_content(
    db_storage_client: TestClient, auth_headers: Headers, db: Session
) -> None:
    item = create(db_storage_client, auth_headers)
    photo = upload(db_storage_client, auth_headers, item["id"], JPEG).json()

    response = db_storage_client.delete(
        f"/items/{item['id']}/photos/{photo['id']}", headers=auth_headers
    )

    assert response.status_code == 204
    assert count_files(db) == 0
    assert db_storage_client.get(photo["url"]).status_code == 404


def test_rejected_upload_stores_nothing(
    db_storage_client: TestClient, auth_headers: Headers, db: Session
) -> None:
    item = create(db_storage_client, auth_headers)

    assert upload(db_storage_client, auth_headers, item["id"], b"pas une image").status_code == 422
    assert count_files(db) == 0


def test_storage_read_save_delete(db: Session) -> None:
    storage = DatabaseStorage(db)

    assert storage.read("items/1/a.jpg") is None
    storage.save("items/1/a.jpg", b"un")
    storage.save("items/1/a.jpg", b"deux")  # même clé : remplacé
    assert storage.read("items/1/a.jpg") == b"deux"
    storage.delete("items/1/a.jpg")
    assert storage.read("items/1/a.jpg") is None


def test_content_type() -> None:
    assert content_type("items/1/a.jpg") == "image/jpeg"
    assert content_type("items/1/a.WEBP") == "image/webp"
    assert content_type("items/1/a") == "application/octet-stream"


def test_client_address() -> None:
    headers = {"x-real-ip": "203.0.113.7", "x-forwarded-for": "198.51.100.1, 10.0.0.1"}

    assert client_address(headers, "10.0.0.1", trust_forwarded=True) == "203.0.113.7"
    assert (
        client_address({"x-forwarded-for": "198.51.100.1, 10.0.0.1"}, None, trust_forwarded=True)
        == "198.51.100.1"
    )
    # Hors Vercel, les en-têtes sont ignorés : n'importe qui pourrait les inventer.
    assert client_address(headers, "10.0.0.1", trust_forwarded=False) == "10.0.0.1"
    assert client_address({}, None, trust_forwarded=False) == "inconnue"


@pytest.mark.parametrize(
    ("given", "expected"),
    [
        ("postgres://u:p@h/db?sslmode=require", "postgresql+psycopg://u:p@h/db?sslmode=require"),
        ("postgresql://u:p@h/db", "postgresql+psycopg://u:p@h/db"),
        ("postgresql+psycopg://u:p@h/db", "postgresql+psycopg://u:p@h/db"),
    ],
)
def test_database_url_uses_psycopg(given: str, expected: str) -> None:
    config = AppConfig(_env_file=None, jwt_secret="x" * 32, database_url=given)
    assert config.database_url == expected
