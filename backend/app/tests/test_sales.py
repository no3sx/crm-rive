from datetime import date, timedelta

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models import User
from app.services.settings import ensure_settings
from app.tests.test_items import create

Headers = dict[str, str]

# Cas de référence (docs/business-rules.md) : achat 1 400 €, frais 200 €, vente 2 400 €.
SALE = {"sale_price": 2_400_00, "sale_date": "2026-11-10", "channel": "Leboncoin"}


def create_with_expenses(client: TestClient, headers: Headers, **overrides: object) -> dict:
    item = create(client, headers, **overrides)
    expense = {"type": "nettoyage", "amount": 200_00, "date": "2026-11-05"}
    assert (
        client.post(f"/items/{item['id']}/expenses", json=expense, headers=headers).status_code
        == 201
    )
    return item


def sell(client: TestClient, headers: Headers, item_id: int, **overrides: object):
    return client.post(f"/items/{item_id}/sell", json=SALE | overrides, headers=headers)


def test_sell_computes_the_net_and_marks_the_item_sold(
    client: TestClient, auth_headers: Headers
) -> None:
    item = create_with_expenses(client, auth_headers)

    response = sell(client, auth_headers, item["id"], payment_method="virement", buyer_name="Léa")

    assert response.status_code == 201, response.text
    sale = response.json()
    # Réglages par défaut : ACRE (9,3 %) + formation (0,1 %), sans versement libératoire.
    assert (sale["rate_social_bp"], sale["rate_income_tax_bp"], sale["rate_training_bp"]) == (
        930,
        0,
        10,
    )
    assert sale["revenue"] == 2_400_00
    assert sale["levies"] == {"social": 223_20, "income_tax": 0, "training": 2_40, "total": 225_60}
    assert sale["cost_price"] == 1_600_00
    assert sale["net"] == 574_40
    assert sale["income_tax_included"] is False
    assert sale["days_in_stock"] == 8
    assert sale["channel"] == "leboncoin"
    assert sale["item_title"] == "Togo 1 place Marsala"

    detail = client.get(f"/items/{item['id']}", headers=auth_headers).json()
    assert detail["status"] == "vendu"
    assert detail["days_in_stock"] == 8  # figé à la date de vente
    assert [s["id"] for s in detail["sales"]] == [sale["id"]]


def test_example_cases_with_income_tax_withholding(
    client: TestClient, auth_headers: Headers, db: Session, user: User
) -> None:
    """Cas de référence : 249,60 € et 550,40 € avec ACRE ; 321,60 € et 478,40 € sans."""
    settings = ensure_settings(db, user.id)
    settings.income_tax_withholding_enabled = True
    settings.acre_end_date = date(2026, 11, 9)  # l'ACRE s'arrête entre les deux ventes
    db.commit()
    first = create_with_expenses(client, auth_headers)
    second = create_with_expenses(client, auth_headers)

    with_acre = sell(client, auth_headers, first["id"], sale_date="2026-11-09").json()
    without_acre = sell(client, auth_headers, second["id"], sale_date="2026-11-10").json()

    assert with_acre["rate_social_bp"] == 930
    assert (with_acre["levies"]["total"], with_acre["net"]) == (249_60, 550_40)
    assert without_acre["rate_social_bp"] == 1230
    assert (without_acre["levies"]["total"], without_acre["net"]) == (321_60, 478_40)
    assert with_acre["income_tax_included"] is True


def test_rates_are_frozen_on_the_sale(
    client: TestClient, auth_headers: Headers, db: Session, user: User
) -> None:
    item = create_with_expenses(client, auth_headers)
    sale = sell(client, auth_headers, item["id"]).json()

    settings = ensure_settings(db, user.id)
    settings.rate_training_goods_bp = 500
    settings.acre_rate_social_goods_bp = 2000
    settings.income_tax_withholding_enabled = True
    db.commit()

    after = client.get("/sales", headers=auth_headers).json()["sales"][0]
    assert after["id"] == sale["id"]
    assert after["net"] == 574_40
    assert after["rate_social_bp"] == 930


def test_shipping_and_fees(client: TestClient, auth_headers: Headers) -> None:
    item = create_with_expenses(client, auth_headers)

    sale = sell(
        client,
        auth_headers,
        item["id"],
        shipping_charged=100_00,
        shipping_cost=80_00,
        platform_fees=120_00,
    ).json()

    assert sale["revenue"] == 2_500_00
    assert sale["levies"]["total"] == 235_00  # 9,4 % de 2 500 €
    assert sale["net"] == 2_500_00 - 235_00 - 1_600_00 - 120_00 - 80_00


def test_sale_is_refused_when_the_item_cannot_be_sold(
    client: TestClient, auth_headers: Headers, other_user_headers: Headers
) -> None:
    item = create(client, auth_headers)
    cancelled = create(client, auth_headers)
    client.request("DELETE", f"/items/{cancelled['id']}", json={"note": "x"}, headers=auth_headers)

    assert sell(client, auth_headers, cancelled["id"]).status_code == 409
    assert sell(client, other_user_headers, item["id"]).status_code == 404
    assert sell(client, auth_headers, item["id"], sale_date="2026-11-01").status_code == 422
    assert sell(client, auth_headers, item["id"], channel=" ").status_code == 422
    assert sell(client, auth_headers, item["id"], sale_price=-1).status_code == 422
    tomorrow = (date.today() + timedelta(days=1)).isoformat()
    assert sell(client, auth_headers, item["id"], sale_date=tomorrow).status_code == 422
    assert sell(client, auth_headers, item["id"]).status_code == 201
    again = sell(client, auth_headers, item["id"])
    assert again.status_code == 409 and "déjà vendue" in again.json()["detail"]
    # Une pièce vendue ne s'annule pas et ne change pas de statut tant que la vente existe.
    url = f"/items/{item['id']}"
    assert client.patch(url, json={"status": "en_vente"}, headers=auth_headers).status_code == 409
    blocked = client.request("DELETE", url, json={"note": "x"}, headers=auth_headers)
    assert blocked.status_code == 409


def test_cancelled_sale_is_kept_and_frees_the_item(
    client: TestClient, auth_headers: Headers, other_user_headers: Headers
) -> None:
    item = create_with_expenses(client, auth_headers)
    sale = sell(client, auth_headers, item["id"]).json()
    url = f"/sales/{sale['id']}"

    assert client.delete(url, headers=other_user_headers).status_code == 404
    response = client.request(
        "DELETE", url, json={"note": "Acheteur rétracté"}, headers=auth_headers
    )

    assert response.status_code == 200
    assert response.json()["cancelled_at"] is not None
    assert client.delete(url, headers=auth_headers).status_code == 409
    # La vente sort du chiffre d'affaires…
    listing = client.get("/sales", headers=auth_headers).json()
    assert listing == {"sales": [], "months": []}
    # … la pièce repasse « en vente », et l'historique garde la vente annulée.
    detail = client.get(f"/items/{item['id']}", headers=auth_headers).json()
    assert detail["status"] == "en_vente"
    assert detail["sales"][0]["cancellation_note"] == "Acheteur rétracté"
    # La pièce peut être revendue.
    resold = sell(client, auth_headers, item["id"], sale_price=2_200_00)
    assert resold.status_code == 201
    history = client.get(f"/items/{item['id']}", headers=auth_headers).json()["sales"]
    assert [entry["cancelled_at"] is None for entry in history] == [False, True]


def test_sales_filters(client: TestClient, auth_headers: Headers) -> None:
    for sale_date, channel, price in (
        ("2026-10-10", "leboncoin", 500_00),
        ("2026-10-25", "Selency", 900_00),
        ("2026-11-03", "LEBONCOIN ", 700_00),
    ):
        item = create(client, auth_headers, purchase_price=100_00, purchase_date="2026-10-01")
        assert (
            sell(
                client,
                auth_headers,
                item["id"],
                sale_date=sale_date,
                channel=channel,
                sale_price=price,
            ).status_code
            == 201
        )

    def prices(query: str) -> list[int]:
        response = client.get(f"/sales{query}", headers=auth_headers)
        assert response.status_code == 200
        return [sale["sale_price"] for sale in response.json()["sales"]]

    assert prices("") == [700_00, 900_00, 500_00]  # les plus récentes d'abord
    assert prices("?from=2026-10-25") == [700_00, 900_00]
    assert prices("?to=2026-10-25") == [900_00, 500_00]
    assert prices("?from=2026-10-11&to=2026-10-30") == [900_00]
    assert prices("?channel=Leboncoin") == [700_00, 500_00]
    assert prices("?channel=selency&from=2026-11-01") == []
    assert client.get("/sales").status_code == 401


def test_monthly_totals_deduct_general_expenses(client: TestClient, auth_headers: Headers) -> None:
    for sale_date, price in (
        ("2026-10-10", 500_00),
        ("2026-10-25", 900_00),
        ("2026-11-03", 700_00),
    ):
        item = create(client, auth_headers, purchase_price=100_00, purchase_date="2026-10-01")
        sell(client, auth_headers, item["id"], sale_date=sale_date, sale_price=price)
    for expense_date, amount in (("2026-10-15", 30_00), ("2026-09-20", 12_00)):
        general = {"type": "autre", "amount": amount, "date": expense_date}
        assert client.post("/expenses", json=general, headers=auth_headers).status_code == 201

    months = client.get("/sales", headers=auth_headers).json()["months"]

    # Octobre : 1 400 € de CA, 9,4 % de prélèvements, 200 € d'achats, 30 € de frais généraux.
    assert months == [
        {
            "month": "2026-11",
            "sales_count": 1,
            "revenue": 700_00,
            "levies": 65_80,
            "sales_net": 534_20,
            "general_expenses": 0,
            "net": 534_20,
        },
        {
            "month": "2026-10",
            "sales_count": 2,
            "revenue": 1_400_00,
            "levies": 131_60,
            "sales_net": 1_068_40,
            "general_expenses": 30_00,
            "net": 1_038_40,
        },
        {
            "month": "2026-09",
            "sales_count": 0,
            "revenue": 0,
            "levies": 0,
            "sales_net": 0,
            "general_expenses": 12_00,
            "net": -12_00,
        },
    ]
    # Les frais généraux ne se rattachent à aucun canal : absents d'une vue filtrée par canal.
    by_channel = client.get("/sales?channel=leboncoin", headers=auth_headers).json()["months"]
    assert [month["general_expenses"] for month in by_channel] == [0, 0]
    in_period = client.get("/sales?from=2026-10-01", headers=auth_headers).json()["months"]
    assert [month["month"] for month in in_period] == ["2026-11", "2026-10"]


def test_csv_export(client: TestClient, auth_headers: Headers) -> None:
    item = create_with_expenses(client, auth_headers, title="Togo ; 1 place")
    sell(client, auth_headers, item["id"], buyer_name="Léa", shipping_charged=100_00)

    response = client.get("/export/sales.csv", headers=auth_headers)

    assert response.status_code == 200
    assert response.headers["content-type"] == "text/csv; charset=utf-8"
    assert "ventes.csv" in response.headers["content-disposition"]
    text = response.content.decode("utf-8")
    assert text.startswith("﻿Date de vente;N° registre;Pièce;Canal;")
    lines = text.strip().split("\r\n")
    assert len(lines) == 2
    assert lines[1] == (
        '10/11/2026;1;"Togo ; 1 place";leboncoin;2400,00;100,00;2500,00;232,50;0,00;2,50;235,00;'
        "1400,00;200,00;1600,00;0,00;0,00;665,00;26,60;41,56;8;;Léa"
    )
    assert client.get("/export/sales.csv").status_code == 401
    empty = client.get("/export/sales.csv?channel=selency", headers=auth_headers)
    assert len(empty.content.decode("utf-8").strip().split("\r\n")) == 1
