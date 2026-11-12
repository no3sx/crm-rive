from datetime import date

from fastapi.testclient import TestClient

Headers = dict[str, str]


def test_add_list_delete(client: TestClient, auth_headers: Headers) -> None:
    first = client.post(
        "/other-revenues",
        json={"amount": 3_000_00, "date": "2026-10-10", "label": "Mission API"},
        headers=auth_headers,
    )
    second = client.post(
        "/other-revenues",
        json={"amount": 800_00, "activity_type": "services_bic"},
        headers=auth_headers,
    )

    assert first.status_code == 201 and second.status_code == 201
    assert first.json()["activity_type"] == "services_bnc"  # par défaut
    assert second.json()["date"] == date.today().isoformat()
    listed = client.get("/other-revenues", headers=auth_headers).json()
    assert [revenue["amount"] for revenue in listed] == [800_00, 3_000_00]  # plus récents d'abord

    url = f"/other-revenues/{first.json()['id']}"
    assert client.delete(url, headers=auth_headers).status_code == 204
    assert client.delete(url, headers=auth_headers).status_code == 404
    assert len(client.get("/other-revenues", headers=auth_headers).json()) == 1


def test_invalid_revenues_are_rejected(client: TestClient, auth_headers: Headers) -> None:
    for payload in ({}, {"amount": -1}, {"amount": 100, "activity_type": "vente"}):
        response = client.post("/other-revenues", json=payload, headers=auth_headers)
        assert response.status_code == 422, payload
    assert client.get("/other-revenues").status_code == 401


def test_revenues_are_private_and_count_in_thresholds(
    client: TestClient, auth_headers: Headers, other_user_headers: Headers
) -> None:
    today = date.today().isoformat()
    created = client.post(
        "/other-revenues", json={"amount": 30_000_00, "date": today}, headers=auth_headers
    ).json()

    assert client.get("/other-revenues", headers=other_user_headers).json() == []
    stolen = client.delete(f"/other-revenues/{created['id']}", headers=other_user_headers)
    assert stolen.status_code == 404
    thresholds = client.get("/dashboard/thresholds", headers=auth_headers).json()
    assert thresholds["services_revenue"] == 30_000_00
    services = next(g for g in thresholds["gauges"] if g["key"] == "vat_services")
    assert (services["percent_bp"], services["alert_percent"]) == (8000, 70)
