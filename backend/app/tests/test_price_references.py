from fastapi.testclient import TestClient

Headers = dict[str, str]


def add(client: TestClient, headers: Headers, **body: object) -> dict:
    values = {
        "brand": "Ligne Roset",
        "model": "Togo",
        "price": 2_000_00,
        "observed_at": "2026-11-01",
    }
    response = client.post("/price-references", json=values | body, headers=headers)
    assert response.status_code == 201, response.text
    return response.json()


def test_add_list_and_stats(client: TestClient, auth_headers: Headers) -> None:
    first = add(client, auth_headers, variant="1 place", condition="bon", source="leboncoin")
    add(
        client,
        auth_headers,
        brand="ligne roset",
        model="TOGO",
        price=2_400_00,
        is_sold_price=True,
        observed_at="2026-11-05",
    )
    add(
        client,
        auth_headers,
        brand="Vitra",
        model="Eames DSW",
        price=120_00,
        observed_at="2026-10-20",
    )

    assert first["variant"] == "1 place" and first["is_sold_price"] is False
    listed = client.get("/price-references", headers=auth_headers).json()
    assert [entry["price"] for entry in listed] == [2_400_00, 2_000_00, 120_00]
    togo = client.get("/price-references?brand=LIGNE ROSET&model=togo", headers=auth_headers)
    assert [entry["price"] for entry in togo.json()] == [2_400_00, 2_000_00]

    stats = client.get("/price-references/stats", headers=auth_headers).json()
    assert stats[0] == {
        "brand": "ligne roset",
        "model": "TOGO",
        "count": 2,
        "sold_count": 1,
        "median": 2_200_00,
        "min": 2_000_00,
        "max": 2_400_00,
        "last_observed_at": "2026-11-05",
    }
    assert stats[1]["model"] == "Eames DSW"


def test_invalid_references_are_rejected(client: TestClient, auth_headers: Headers) -> None:
    for body in ({"brand": ""}, {"price": -1}, {"condition": "abime"}):
        values = {"brand": "Vitra", "model": "DSW", "price": 1} | body
        assert (
            client.post("/price-references", json=values, headers=auth_headers).status_code == 422
        )


def test_delete_and_privacy(
    client: TestClient, auth_headers: Headers, other_user_headers: Headers
) -> None:
    reference = add(client, auth_headers)
    url = f"/price-references/{reference['id']}"

    assert client.get("/price-references", headers=other_user_headers).json() == []
    assert client.get("/price-references/stats", headers=other_user_headers).json() == []
    assert client.delete(url, headers=other_user_headers).status_code == 404
    assert client.delete(url, headers=auth_headers).status_code == 204
    assert client.get("/price-references/stats", headers=auth_headers).json() == []
    assert client.get("/price-references").status_code == 401
