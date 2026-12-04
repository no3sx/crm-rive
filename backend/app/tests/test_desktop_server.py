"""Serveur de l'application Mac (desktop/server.py) : interface et API sur un seul port."""

import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "desktop"))

from server import make_app  # noqa: E402


@pytest.fixture
def client(tmp_path: Path) -> TestClient:
    (tmp_path / "index.html").write_text("<!doctype html><title>CRM Rive</title>")
    (tmp_path / "assets").mkdir()
    (tmp_path / "assets" / "index-abc.js").write_text("console.log(1)")
    (tmp_path / "favicon.svg").write_text("<svg/>")
    return TestClient(make_app(tmp_path))


def test_api_is_served_under_prefix(client: TestClient) -> None:
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_unknown_page_returns_interface(client: TestClient) -> None:
    for path in ("/", "/stock", "/pieces/12", "/reglages"):
        response = client.get(path)
        assert response.status_code == 200, path
        assert "CRM Rive" in response.text
        assert response.headers["cache-control"] == "no-cache"


def test_static_file_and_asset_cache(client: TestClient) -> None:
    assert client.get("/favicon.svg").text == "<svg/>"
    asset = client.get("/assets/index-abc.js")
    assert asset.status_code == 200
    assert "immutable" in asset.headers["cache-control"]


def test_missing_asset_is_404_not_interface(client: TestClient) -> None:
    assert client.get("/assets/ancien-fichier.js").status_code == 404


def test_api_errors_stay_json(client: TestClient) -> None:
    response = client.get("/api/items")
    assert response.status_code == 401
    assert response.headers["content-type"].startswith("application/json")


def test_other_methods_refused_outside_api(client: TestClient) -> None:
    assert client.post("/stock").status_code == 405
