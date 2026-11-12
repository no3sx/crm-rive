from datetime import UTC, datetime, timedelta

from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.security import create_access_token, hash_password, verify_password
from app.models.user import User
from app.services.accounts import authenticate, sync_admin_user
from app.tests.conftest import TEST_EMAIL, TEST_PASSWORD


def test_health(client: TestClient) -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_login_returns_a_working_token(client: TestClient, user: User) -> None:
    response = client.post("/auth/login", json={"email": TEST_EMAIL, "password": TEST_PASSWORD})
    assert response.status_code == 200
    body = response.json()
    assert body["token_type"] == "bearer"

    me = client.get("/auth/me", headers={"Authorization": f"Bearer {body['access_token']}"})
    assert me.status_code == 200
    assert me.json() == {"id": user.id, "email": TEST_EMAIL}


def test_login_ignores_email_case_and_spaces(client: TestClient, user: User) -> None:
    response = client.post(
        "/auth/login", json={"email": "  Test@Example.COM ", "password": TEST_PASSWORD}
    )
    assert response.status_code == 200


def test_login_rejects_wrong_password(client: TestClient, user: User) -> None:
    response = client.post("/auth/login", json={"email": TEST_EMAIL, "password": "mauvais"})
    assert response.status_code == 401
    assert response.json()["detail"] == "E-mail ou mot de passe incorrect."


def test_login_rejects_unknown_email(client: TestClient, user: User) -> None:
    response = client.post(
        "/auth/login", json={"email": "inconnu@example.com", "password": TEST_PASSWORD}
    )
    assert response.status_code == 401


def test_me_requires_a_token(client: TestClient) -> None:
    assert client.get("/auth/me").status_code == 401


def test_me_rejects_an_invalid_token(client: TestClient) -> None:
    response = client.get("/auth/me", headers={"Authorization": "Bearer pas-un-jeton"})
    assert response.status_code == 401


def test_me_rejects_an_expired_token(client: TestClient, user: User) -> None:
    issued = datetime.now(UTC) - timedelta(days=31)
    token = create_access_token(user.id, now=issued)
    response = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 401


def test_me_rejects_a_token_for_a_deleted_user(client: TestClient, db: Session) -> None:
    token = create_access_token(999_999)
    response = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 401


def test_password_hash_roundtrip() -> None:
    hashed = hash_password("secret")
    assert hashed != "secret"
    assert verify_password("secret", hashed)
    assert not verify_password("autre", hashed)


def test_long_passwords_are_not_truncated() -> None:
    base = "x" * 80
    hashed = hash_password(base + "a")
    assert verify_password(base + "a", hashed)
    assert not verify_password(base + "b", hashed)


def test_verify_password_handles_a_corrupted_hash() -> None:
    assert not verify_password("secret", "pas-un-hash-bcrypt")


def test_sync_admin_user_creates_then_updates_without_duplicate(db: Session) -> None:
    created = sync_admin_user(db, "Moi@Example.com", "premier")
    assert created.email == "moi@example.com"
    assert authenticate(db, "moi@example.com", "premier") is not None

    updated = sync_admin_user(db, "moi@example.com", "second")
    assert updated.id == created.id
    assert authenticate(db, "moi@example.com", "premier") is None
    assert authenticate(db, "moi@example.com", "second") is not None
    assert db.scalar(select(func.count()).select_from(User)) == 1


def test_sync_admin_user_renames_the_single_account_when_email_changes(db: Session) -> None:
    created = sync_admin_user(db, "ancien@example.com", "secret")

    renamed = sync_admin_user(db, "nouveau@example.com", "secret")

    assert renamed.id == created.id
    assert authenticate(db, "ancien@example.com", "secret") is None
    assert authenticate(db, "nouveau@example.com", "secret") is not None
    assert db.scalar(select(func.count()).select_from(User)) == 1
