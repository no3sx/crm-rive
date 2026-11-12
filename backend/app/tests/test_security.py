"""Garde-fous avant la mise en ligne : essais de connexion, configuration de production."""

from fastapi.testclient import TestClient

from app.core.config import AppConfig, production_problems
from app.models import User
from app.services.login_guard import MAX_FAILURES, WINDOW_SECONDS, LoginGuard
from app.tests.conftest import TEST_EMAIL, TEST_PASSWORD

GOOD_SECRET = "0123456789abcdef0123456789abcdef"


def test_login_is_blocked_after_too_many_failures(client: TestClient, user: User) -> None:
    wrong = {"email": TEST_EMAIL, "password": "mauvais"}
    for _ in range(MAX_FAILURES):
        assert client.post("/auth/login", json=wrong).status_code == 401

    blocked = client.post("/auth/login", json={"email": TEST_EMAIL, "password": TEST_PASSWORD})

    assert blocked.status_code == 429
    assert "Trop d'essais" in blocked.json()["detail"]
    assert int(blocked.headers["retry-after"]) > 0


def test_a_successful_login_clears_the_failures(client: TestClient, user: User) -> None:
    wrong = {"email": TEST_EMAIL, "password": "mauvais"}
    right = {"email": TEST_EMAIL, "password": TEST_PASSWORD}
    for _ in range(MAX_FAILURES - 1):
        client.post("/auth/login", json=wrong)
    assert client.post("/auth/login", json=right).status_code == 200
    for _ in range(MAX_FAILURES - 1):
        client.post("/auth/login", json=wrong)

    assert client.post("/auth/login", json=right).status_code == 200


def test_guard_window_and_isolation_between_addresses() -> None:
    guard = LoginGuard()
    for second in range(MAX_FAILURES):
        guard.record_failure("1.2.3.4", now=1000.0 + second)

    assert guard.seconds_to_wait("1.2.3.4", now=1010.0) > 0
    assert guard.seconds_to_wait("5.6.7.8", now=1010.0) == 0  # une autre adresse n'est pas gênée
    assert guard.seconds_to_wait("1.2.3.4", now=1000.0 + WINDOW_SECONDS - 1) > 0
    # Le plus ancien échec sort de la fenêtre : un nouvel essai est permis.
    assert guard.seconds_to_wait("1.2.3.4", now=1000.0 + WINDOW_SECONDS) == 0


def config(**overrides: object) -> AppConfig:
    values = {
        "environment": "production",
        "jwt_secret": GOOD_SECRET,
        "admin_email": "moi@example.com",
        "admin_password": "un-vrai-mot-de-passe",
    }
    return AppConfig(_env_file=None, **(values | overrides))


def test_production_config_is_accepted_when_strong() -> None:
    assert production_problems(config()) == []


def test_production_refuses_weak_secrets() -> None:
    assert "JWT_SECRET" in production_problems(config(jwt_secret="change-moi"))[0]
    assert "JWT_SECRET" in production_problems(config(jwt_secret="trop-court"))[0]
    assert "ADMIN_PASSWORD" in production_problems(config(admin_password="change-moi"))[0]
    assert "ADMIN_PASSWORD" in production_problems(config(admin_password="court"))[0]
    assert "ADMIN_EMAIL" in production_problems(config(admin_email=None))[0]
    assert len(production_problems(config(jwt_secret="x", admin_password="y"))) == 2


def test_development_is_not_constrained() -> None:
    weak = config(environment="development", jwt_secret="x", admin_password="change-moi")

    assert production_problems(weak) == []
