from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models import User
from app.services.settings import ensure_settings
from app.tests.test_items import create

Headers = dict[str, str]

# Cas de référence (docs/business-rules.md) : achat 1 400 €, frais 200 €, revente 2 400 €.
BEFORE_PURCHASE = {
    "purchase_price": 1_400_00,
    "estimated_expenses": 200_00,
    "resale_price": 2_400_00,
}


def simulate(client: TestClient, headers: Headers, **body: object):
    return client.post("/simulate", json=body, headers=headers)


def test_before_purchase_with_default_settings(client: TestClient, auth_headers: Headers) -> None:
    response = simulate(client, auth_headers, sale_date="2026-12-01", **BEFORE_PURCHASE)

    assert response.status_code == 200, response.text
    result = response.json()
    # ACRE (9,3 %) + formation (0,1 %), sans versement libératoire.
    assert result["levies"]["total"] == 225_60
    assert result["net"] == 574_40
    assert result["income_tax_included"] is False
    # 2 400 − 225,60 − 200 de frais − 300 € d'objectif de net.
    assert result["max_purchase_price"] == 1_674_40
    assert result["min_net_target"] == 300_00
    assert result["break_even_price"] == 1_766_01
    assert result["reference"] is None


def test_example_cases(client: TestClient, auth_headers: Headers, db: Session, user: User) -> None:
    ensure_settings(db, user.id).income_tax_withholding_enabled = True
    db.commit()

    with_acre = simulate(client, auth_headers, sale_date="2027-09-30", **BEFORE_PURCHASE).json()
    without_acre = simulate(client, auth_headers, sale_date="2027-10-01", **BEFORE_PURCHASE).json()

    assert (with_acre["levies"]["total"], with_acre["net"]) == (249_60, 550_40)
    assert (without_acre["levies"]["total"], without_acre["net"]) == (321_60, 478_40)
    assert without_acre["max_purchase_price"] == 1_578_40


def test_fees_and_shipping(client: TestClient, auth_headers: Headers) -> None:
    result = simulate(
        client,
        auth_headers,
        sale_date="2026-12-01",
        shipping_charged=100_00,
        platform_fees=120_00,
        shipping_cost=80_00,
        **BEFORE_PURCHASE,
    ).json()

    assert result["revenue"] == 2_500_00
    assert (result["platform_fees"], result["shipping_cost"]) == (120_00, 80_00)
    assert result["net"] == 2_500_00 - 235_00 - 1_600_00 - 120_00 - 80_00


def test_unreachable_target(client: TestClient, auth_headers: Headers) -> None:
    result = simulate(client, auth_headers, purchase_price=50_00, resale_price=200_00).json()

    assert result["max_purchase_price"] is None


def test_item_in_stock_uses_its_price_and_expenses(
    client: TestClient, auth_headers: Headers, other_user_headers: Headers
) -> None:
    item = create(client, auth_headers, brand="Ligne Roset", model="Togo")
    client.post(
        f"/items/{item['id']}/expenses",
        json={"type": "nettoyage", "amount": 200_00},
        headers=auth_headers,
    )
    client.post(
        "/price-references",
        json={"brand": "ligne roset", "model": "togo", "price": 2_300_00},
        headers=auth_headers,
    )

    result = simulate(
        client, auth_headers, item_id=item["id"], resale_price=2_400_00, sale_date="2026-12-01"
    ).json()

    assert (result["purchase_price"], result["expenses_total"]) == (1_400_00, 200_00)
    assert result["net"] == 574_40
    assert result["reference"]["median"] == 2_300_00
    stolen = simulate(client, other_user_headers, item_id=item["id"], resale_price=1)
    assert stolen.status_code == 404


def test_reference_by_brand_and_model(client: TestClient, auth_headers: Headers) -> None:
    for price in (1_800_00, 2_200_00):
        client.post(
            "/price-references",
            json={"brand": "Ligne Roset", "model": "Togo", "price": price},
            headers=auth_headers,
        )

    result = simulate(
        client, auth_headers, brand="ligne roset", model="togo", **BEFORE_PURCHASE
    ).json()

    assert (result["reference"]["count"], result["reference"]["median"]) == (2, 2_000_00)


def test_invalid_simulations(client: TestClient, auth_headers: Headers) -> None:
    assert simulate(client, auth_headers, resale_price=100).status_code == 422
    both = simulate(client, auth_headers, item_id=1, purchase_price=1, resale_price=1)
    assert both.status_code == 422
    assert both.json()["detail"] == "Indique soit une pièce du stock, soit un prix d'achat."
    assert simulate(client, auth_headers, purchase_price=-1, resale_price=1).status_code == 422
    assert client.post("/simulate", json=BEFORE_PURCHASE).status_code == 401
