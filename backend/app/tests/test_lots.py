import pytest
from fastapi.testclient import TestClient

from app.services.lots import split_evenly
from app.tests.test_items import create

Headers = dict[str, str]

LOT = {
    "label": "Lot Togo gris",
    "total_price": 3_000_00,
    "purchase_date": "2026-11-02",
    "seller_name": "Mme Petit",
    "seller_phone": "06 00 00 00 00",
    "purchase_address": "3 quai Saint-Antoine, 69002 Lyon",
    "purchase_channel": "leboncoin",
    "items": [
        {"title": "Togo 3 places gris", "condition": "a_nettoyer"},
        {"title": "Togo 1 place gris"},
        {"title": "Pouf Togo bleu marine"},
    ],
}


@pytest.mark.parametrize(
    ("total", "count", "expected"),
    [
        (3_000_00, 3, [1_000_00, 1_000_00, 1_000_00]),
        (1_000_00, 3, [333_34, 333_33, 333_33]),
        (1, 3, [1, 0, 0]),
        (0, 2, [0, 0]),
        (500_00, 1, [500_00]),
    ],
)
def test_split_evenly_always_sums_to_the_total(total: int, count: int, expected: list[int]) -> None:
    assert split_evenly(total, count) == expected
    assert sum(split_evenly(total, count)) == total


def test_lot_is_split_evenly_by_default(client: TestClient, auth_headers: Headers) -> None:
    response = client.post("/lots", json=LOT | {"total_price": 1_000_00}, headers=auth_headers)

    assert response.status_code == 201, response.text
    lot = response.json()
    assert [item["purchase_price"] for item in lot["items"]] == [333_34, 333_33, 333_33]
    # Une ligne de registre par pièce, dans l'ordre, avec les informations d'achat du lot.
    assert [item["register_number"] for item in lot["items"]] == [1, 2, 3]
    assert {item["seller_name"] for item in lot["items"]} == {"Mme Petit"}
    assert {item["purchase_address"] for item in lot["items"]} == {LOT["purchase_address"]}
    assert {item["purchase_channel"] for item in lot["items"]} == {"leboncoin"}
    assert {item["lot_id"] for item in lot["items"]} == {lot["id"]}
    assert lot["items"][0]["condition"] == "a_nettoyer"


def test_lot_with_manual_prices_must_match_the_total(
    client: TestClient, auth_headers: Headers
) -> None:
    def post(prices: list[int | None]) -> int:
        items = [
            piece | {"purchase_price": price}
            for piece, price in zip(LOT["items"], prices, strict=True)
        ]
        return client.post("/lots", json=LOT | {"items": items}, headers=auth_headers).status_code

    assert post([2_000_00, 700_00, 300_00]) == 201
    assert post([2_000_00, 700_00, 299_99]) == 422  # un centime d'écart
    assert post([2_000_00, None, None]) == 422  # tout ou rien


def test_wrong_sum_message_shows_both_amounts(client: TestClient, auth_headers: Headers) -> None:
    items = [piece | {"purchase_price": 1_000_33} for piece in LOT["items"]]

    response = client.post("/lots", json=LOT | {"items": items}, headers=auth_headers)

    assert response.status_code == 422
    assert response.json()["detail"] == (
        "La somme des prix des pièces (3 000,99 €) doit être égale au prix du lot (3 000,00 €)."
    )


def test_a_lot_needs_at_least_two_pieces(client: TestClient, auth_headers: Headers) -> None:
    response = client.post("/lots", json=LOT | {"items": LOT["items"][:1]}, headers=auth_headers)

    assert response.status_code == 422


def test_item_detail_points_to_its_lot(client: TestClient, auth_headers: Headers) -> None:
    lot = client.post("/lots", json=LOT, headers=auth_headers).json()

    item = client.get(f"/items/{lot['items'][1]['id']}", headers=auth_headers).json()

    assert item["lot"]["id"] == lot["id"]
    assert item["lot"]["total_price"] == 3_000_00
    assert [piece["title"] for piece in item["lot"]["items"]] == [
        "Togo 3 places gris",
        "Togo 1 place gris",
        "Pouf Togo bleu marine",
    ]


def test_lot_prices_can_be_reallocated_by_hand(client: TestClient, auth_headers: Headers) -> None:
    lot = client.post("/lots", json=LOT, headers=auth_headers).json()
    ids = [item["id"] for item in lot["items"]]
    url = f"/lots/{lot['id']}/prices"

    def put(prices: dict[int, int]) -> int:
        body = {"prices": [{"item_id": i, "purchase_price": p} for i, p in prices.items()]}
        return client.put(url, json=body, headers=auth_headers).status_code

    assert put({ids[0]: 2_200_00, ids[1]: 600_00, ids[2]: 200_00}) == 200
    after = client.get(f"/lots/{lot['id']}", headers=auth_headers).json()
    assert [item["purchase_price"] for item in after["items"]] == [2_200_00, 600_00, 200_00]

    assert put({ids[0]: 2_200_00, ids[1]: 600_00, ids[2]: 200_01}) == 422  # somme fausse
    assert put({ids[0]: 2_400_00, ids[1]: 600_00}) == 422  # une pièce oubliée
    outsider = create(client, auth_headers)["id"]
    assert put({ids[0]: 2_200_00, ids[1]: 600_00, outsider: 200_00}) == 422


def test_price_of_a_lot_item_changes_only_through_the_lot(
    client: TestClient, auth_headers: Headers
) -> None:
    lot = client.post("/lots", json=LOT, headers=auth_headers).json()
    url = f"/items/{lot['items'][0]['id']}"

    blocked = client.patch(url, json={"purchase_price": 1}, headers=auth_headers)
    allowed = client.patch(url, json={"location": "cellier"}, headers=auth_headers)

    assert blocked.status_code == 409
    assert "lot" in blocked.json()["detail"]
    assert allowed.status_code == 200


def test_lots_are_private_to_their_owner(
    client: TestClient, auth_headers: Headers, other_user_headers: Headers
) -> None:
    lot = client.post("/lots", json=LOT, headers=auth_headers).json()

    assert client.get(f"/lots/{lot['id']}", headers=other_user_headers).status_code == 404
