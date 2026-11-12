from datetime import date

from fastapi.testclient import TestClient

Headers = dict[str, str]

TOGO = {"title": "Togo 1 place Marsala", "purchase_price": 1_400_00, "purchase_date": "2026-11-02"}


def create(client: TestClient, headers: Headers, **overrides: object) -> dict:
    response = client.post("/items", json=TOGO | overrides, headers=headers)
    assert response.status_code == 201, response.text
    return response.json()


def test_items_require_a_session(client: TestClient) -> None:
    assert client.get("/items").status_code == 401
    assert client.post("/items", json=TOGO).status_code == 401


def test_quick_add_needs_only_a_title_and_a_price(
    client: TestClient, auth_headers: Headers
) -> None:
    response = client.post(
        "/items", json={"title": "  Chaise Eames  ", "purchase_price": 90_00}, headers=auth_headers
    )

    assert response.status_code == 201
    item = response.json()
    assert item["title"] == "Chaise Eames"
    assert item["category"] == "furniture"
    assert item["status"] == "achete"
    assert item["purchase_date"] == date.today().isoformat()
    assert item["register_number"] == 1
    assert item["cost_price"] == 90_00
    assert item["cover_photo_url"] is None
    assert item["photos"] == [] and item["expenses"] == [] and item["lot"] is None


def test_register_fields_are_stored(client: TestClient, auth_headers: Headers) -> None:
    item = create(
        client,
        auth_headers,
        purchase_address="12 rue des Lilas, 69003 Lyon",
        seller_name="M. Durand",
        seller_phone="06 12 34 56 78",
        purchase_channel="leboncoin",
        purchase_payment_method="espèces",
    )

    fetched = client.get(f"/items/{item['id']}", headers=auth_headers).json()
    assert fetched["purchase_address"] == "12 rue des Lilas, 69003 Lyon"
    assert fetched["seller_name"] == "M. Durand"
    assert fetched["seller_phone"] == "06 12 34 56 78"
    assert fetched["purchase_payment_method"] == "espèces"


def test_invalid_items_are_rejected(client: TestClient, auth_headers: Headers) -> None:
    for payload in (
        {"title": "", "purchase_price": 100},
        {"title": "Sans prix"},
        {"title": "Prix négatif", "purchase_price": -1},
        {"title": "Statut inconnu", "purchase_price": 100, "status": "perdu"},
        {"title": "Déjà vendue", "purchase_price": 100, "status": "vendu"},
    ):
        response = client.post("/items", json=payload, headers=auth_headers)
        assert response.status_code in (409, 422), payload


def test_register_numbers_follow_entry_order_and_are_never_reused(
    client: TestClient, auth_headers: Headers
) -> None:
    first = create(client, auth_headers)
    second = create(client, auth_headers, purchase_date="2026-10-01")
    cancelled = client.request(
        "DELETE", f"/items/{second['id']}", json={"note": "Saisie en double"}, headers=auth_headers
    )
    third = create(client, auth_headers)

    assert cancelled.status_code == 200
    assert [first["register_number"], second["register_number"], third["register_number"]] == [
        1,
        2,
        3,
    ]


def test_list_filters(client: TestClient, auth_headers: Headers) -> None:
    create(client, auth_headers)
    create(client, auth_headers, title="Chaise Eames DSW", brand="Vitra", status="en_vente")
    create(client, auth_headers, title="Dracaufeu 1re édition", category="cards")

    def titles(query: str) -> list[str]:
        response = client.get(f"/items{query}", headers=auth_headers)
        assert response.status_code == 200
        return [item["title"] for item in response.json()]

    # Les plus récentes d'abord.
    assert titles("") == ["Dracaufeu 1re édition", "Chaise Eames DSW", "Togo 1 place Marsala"]
    assert titles("?status=en_vente") == ["Chaise Eames DSW"]
    assert titles("?category=cards") == ["Dracaufeu 1re édition"]
    assert titles("?q=vitra") == ["Chaise Eames DSW"]
    assert titles("?q=togo marsala") == ["Togo 1 place Marsala"]
    assert titles("?q=togo&category=cards") == []
    assert client.get("/items?status=perdu", headers=auth_headers).status_code == 422


def test_partial_update_changes_only_the_fields_sent(
    client: TestClient, auth_headers: Headers
) -> None:
    item = create(client, auth_headers, location="cellier", notes="À nettoyer")

    response = client.patch(
        f"/items/{item['id']}",
        json={"location": "tapissier", "notes": None, "purchase_price": 1_350_00},
        headers=auth_headers,
    )

    assert response.status_code == 200
    updated = response.json()
    assert updated["location"] == "tapissier"
    assert updated["notes"] is None
    assert updated["purchase_price"] == 1_350_00
    assert updated["title"] == "Togo 1 place Marsala"
    assert (
        client.patch(f"/items/{item['id']}", json={"title": None}, headers=auth_headers).status_code
        == 422
    )


def test_putting_on_sale_sets_the_listing_date_once(
    client: TestClient, auth_headers: Headers
) -> None:
    item = create(client, auth_headers)
    assert item["listed_at"] is None
    url = f"/items/{item['id']}"

    on_sale = client.patch(url, json={"status": "en_vente"}, headers=auth_headers).json()
    assert on_sale["status"] == "en_vente"
    assert on_sale["listed_at"] == date.today().isoformat()

    # Une date saisie à la main est conservée lors des changements de statut suivants.
    client.patch(url, json={"listed_at": "2026-11-05"}, headers=auth_headers)
    client.patch(url, json={"status": "reserve"}, headers=auth_headers)
    back = client.patch(url, json={"status": "en_vente"}, headers=auth_headers).json()
    assert back["listed_at"] == "2026-11-05"


def test_sold_status_goes_through_the_sale(client: TestClient, auth_headers: Headers) -> None:
    item = create(client, auth_headers)

    response = client.patch(f"/items/{item['id']}", json={"status": "vendu"}, headers=auth_headers)

    assert response.status_code == 409
    assert "enregistre la vente" in response.json()["detail"]


def test_cancel_keeps_the_item_with_its_note(client: TestClient, auth_headers: Headers) -> None:
    item = create(client, auth_headers)
    url = f"/items/{item['id']}"

    assert (
        client.request("DELETE", url, json={"note": " "}, headers=auth_headers).status_code == 422
    )
    response = client.request("DELETE", url, json={"note": "Achat annulé"}, headers=auth_headers)

    assert response.status_code == 200
    assert response.json()["cancelled_at"] is not None
    # La pièce sort du stock mais reste consultable (elle figure toujours au registre).
    assert client.get("/items", headers=auth_headers).json() == []
    kept = client.get(url, headers=auth_headers).json()
    assert kept["cancellation_note"] == "Achat annulé"
    assert kept["register_number"] == item["register_number"]
    # Une pièce annulée est figée.
    assert client.patch(url, json={"title": "Autre"}, headers=auth_headers).status_code == 409
    again = client.request("DELETE", url, json={"note": "Encore"}, headers=auth_headers)
    assert again.status_code == 409


def test_items_are_private_to_their_owner(
    client: TestClient, auth_headers: Headers, other_user_headers: Headers
) -> None:
    item = create(client, auth_headers)
    url = f"/items/{item['id']}"

    assert client.get("/items", headers=other_user_headers).json() == []
    assert client.get(url, headers=other_user_headers).status_code == 404
    assert client.patch(url, json={"title": "Volée"}, headers=other_user_headers).status_code == 404
    stolen = client.request("DELETE", url, json={"note": "x"}, headers=other_user_headers)
    assert stolen.status_code == 404
    # Chaque utilisateur a sa propre numérotation de registre.
    assert create(client, other_user_headers)["register_number"] == 1
