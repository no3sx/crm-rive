from fastapi.testclient import TestClient

from app.tests.test_items import create

Headers = dict[str, str]


def test_item_expenses_add_up_to_the_cost_price(client: TestClient, auth_headers: Headers) -> None:
    item = create(client, auth_headers)
    url = f"/items/{item['id']}"

    for payload in (
        {"type": "transport", "amount": 60_00, "date": "2026-11-03", "note": "Location camion"},
        {"type": "nettoyage", "amount": 140_00, "date": "2026-11-05"},
    ):
        assert client.post(f"{url}/expenses", json=payload, headers=auth_headers).status_code == 201

    detail = client.get(url, headers=auth_headers).json()
    assert [expense["type"] for expense in detail["expenses"]] == ["transport", "nettoyage"]
    assert detail["expenses_total"] == 200_00
    assert detail["cost_price"] == 1_600_00
    # Le coût de revient figure aussi dans la liste du stock.
    assert client.get("/items", headers=auth_headers).json()[0]["cost_price"] == 1_600_00


def test_invalid_expenses_are_rejected(client: TestClient, auth_headers: Headers) -> None:
    item = create(client, auth_headers)
    url = f"/items/{item['id']}/expenses"

    for payload in ({"type": "cadeau", "amount": 100}, {"type": "autre", "amount": -5}, {}):
        assert client.post(url, json=payload, headers=auth_headers).status_code == 422
    assert (
        client.post(
            "/items/999999/expenses", json={"type": "autre", "amount": 1}, headers=auth_headers
        ).status_code
        == 404
    )


def test_general_expenses_stay_out_of_cost_prices(
    client: TestClient, auth_headers: Headers
) -> None:
    item = create(client, auth_headers)
    general = client.post(
        "/expenses",
        json={"type": "autre", "amount": 15_00, "note": "Abonnement"},
        headers=auth_headers,
    )
    attached = client.post(
        "/expenses",
        json={"type": "tapissier", "amount": 300_00, "item_id": item["id"]},
        headers=auth_headers,
    )

    assert general.status_code == 201 and general.json()["item_id"] is None
    assert attached.status_code == 201 and attached.json()["item_id"] == item["id"]
    assert client.get(f"/items/{item['id']}", headers=auth_headers).json()["cost_price"] == 1_700_00

    def amounts(query: str) -> list[int]:
        return [e["amount"] for e in client.get(f"/expenses{query}", headers=auth_headers).json()]

    assert sorted(amounts("")) == [15_00, 300_00]
    assert amounts("?general=true") == [15_00]
    assert amounts("?general=false") == [300_00]
    assert amounts(f"?item_id={item['id']}") == [300_00]


def test_delete_expense(
    client: TestClient, auth_headers: Headers, other_user_headers: Headers
) -> None:
    item = create(client, auth_headers)
    expense = client.post(
        f"/items/{item['id']}/expenses",
        json={"type": "transport", "amount": 60_00},
        headers=auth_headers,
    ).json()
    url = f"/expenses/{expense['id']}"

    assert client.delete(url, headers=other_user_headers).status_code == 404
    assert client.delete(url, headers=auth_headers).status_code == 204
    assert client.delete(url, headers=auth_headers).status_code == 404
    assert client.get(f"/items/{item['id']}", headers=auth_headers).json()["cost_price"] == 1_400_00


def test_no_expense_on_a_cancelled_item(client: TestClient, auth_headers: Headers) -> None:
    item = create(client, auth_headers)
    client.request("DELETE", f"/items/{item['id']}", json={"note": "Erreur"}, headers=auth_headers)

    response = client.post(
        f"/items/{item['id']}/expenses", json={"type": "autre", "amount": 1}, headers=auth_headers
    )

    assert response.status_code == 409
