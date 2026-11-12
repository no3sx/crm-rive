import io

from fastapi.testclient import TestClient
from pypdf import PdfReader

from app.tests.test_items import create
from app.tests.test_photos import PNG, upload

Headers = dict[str, str]


def register(client: TestClient, headers: Headers, query: str = "") -> dict:
    response = client.get(f"/register{query}", headers=headers)
    assert response.status_code == 200, response.text
    return response.json()


def test_rows_follow_the_register_number_and_keep_cancelled_items(
    client: TestClient, auth_headers: Headers
) -> None:
    first = create(
        client,
        auth_headers,
        brand="Ligne Roset",
        model="Togo",
        condition="a_nettoyer",
        purchase_address="12 rue des Lilas, 76000 Rouen",
        seller_name="M. Durand",
        seller_phone="06 12 34 56 78",
        purchase_payment_method="Espèces",
    )
    second = create(client, auth_headers, title="Chaise Eames", purchase_date="2026-10-15")
    client.request(
        "DELETE", f"/items/{second['id']}", json={"note": "Saisie en double"}, headers=auth_headers
    )
    upload(client, auth_headers, first["id"], PNG, kind="justificatif")

    rows = register(client, auth_headers)["rows"]

    assert [row["register_number"] for row in rows] == [1, 2]
    assert rows[0]["description"] == "Togo 1 place Marsala — Ligne Roset Togo — à nettoyer"
    assert rows[0]["proofs_count"] == 1
    assert rows[0]["incomplete"] is False
    assert rows[0]["seller_phone"] == "06 12 34 56 78"
    assert rows[1]["incomplete"] is True
    assert rows[1]["cancellation_note"] == "Saisie en double"
    assert rows[1]["cancelled_at"] is not None


def test_sold_items_stay_in_the_register(client: TestClient, auth_headers: Headers) -> None:
    item = create(client, auth_headers)
    client.post(
        f"/items/{item['id']}/sell",
        json={"sale_price": 2_000_00, "sale_date": "2026-11-10", "channel": "leboncoin"},
        headers=auth_headers,
    )

    assert [row["item_id"] for row in register(client, auth_headers)["rows"]] == [item["id"]]


def test_lot_items_refer_to_their_lot(client: TestClient, auth_headers: Headers) -> None:
    lot = {
        "label": "Lot Togo gris",
        "total_price": 1_000_00,
        "purchase_date": "2026-11-02",
        "items": [{"title": "Togo 3 places"}, {"title": "Pouf"}],
    }
    client.post("/lots", json=lot, headers=auth_headers)

    rows = register(client, auth_headers)["rows"]

    assert [(row["lot_label"], row["purchase_price"]) for row in rows] == [
        ("Lot Togo gris", 500_00),
        ("Lot Togo gris", 500_00),
    ]


def test_date_filter_and_header(client: TestClient, auth_headers: Headers) -> None:
    create(client, auth_headers, purchase_date="2026-10-01")
    create(client, auth_headers, purchase_date="2026-11-02")
    settings = client.get("/settings", headers=auth_headers).json()
    settings |= {"business_name": "Atelier Exemple", "business_siret": "123 456 789 00012"}
    assert client.put("/settings", json=settings, headers=auth_headers).status_code == 200

    filtered = register(client, auth_headers, "?from=2026-11-01")

    assert [row["register_number"] for row in filtered["rows"]] == [2]
    assert (filtered["business_name"], filtered["business_siret"]) == (
        "Atelier Exemple",
        "123 456 789 00012",
    )
    assert register(client, auth_headers, "?to=2026-10-31")["rows"][0]["register_number"] == 1


def test_csv_export(client: TestClient, auth_headers: Headers) -> None:
    create(client, auth_headers, seller_name="M. Durand", purchase_payment_method="Espèces")

    response = client.get("/register/export.csv", headers=auth_headers)

    assert response.status_code == 200
    assert "registre.csv" in response.headers["content-disposition"]
    lines = response.content.decode("utf-8").strip().split("\r\n")
    assert lines[0].startswith("﻿N°;Date d'achat;Désignation;Prix d'achat;")
    assert lines[1] == "1;02/11/2026;Togo 1 place Marsala;1400,00;Espèces;;M. Durand;;;;"


def test_pdf_export(client: TestClient, auth_headers: Headers) -> None:
    create(client, auth_headers, seller_name="M. Durand")
    cancelled = create(client, auth_headers, title="Chaise Eames")
    client.request(
        "DELETE", f"/items/{cancelled['id']}", json={"note": "Doublon"}, headers=auth_headers
    )

    response = client.get("/register/export.pdf", headers=auth_headers)

    assert response.status_code == 200
    assert response.headers["content-type"] == "application/pdf"
    text = "".join(page.extract_text() for page in PdfReader(io.BytesIO(response.content)).pages)
    assert "Registre des objets achetés" in text
    assert "Togo 1 place Marsala" in text and "M. Durand" in text
    assert "1 400 €" in text.replace(" ", " ")
    assert "Doublon" in text


def test_pdf_with_many_rows_spans_several_pages(client: TestClient, auth_headers: Headers) -> None:
    for index in range(60):
        create(client, auth_headers, title=f"Carte {index}", purchase_price=1_00)

    pdf = client.get("/register/export.pdf", headers=auth_headers).content

    assert len(PdfReader(io.BytesIO(pdf)).pages) >= 2


def test_register_is_private(
    client: TestClient, auth_headers: Headers, other_user_headers: Headers
) -> None:
    create(client, auth_headers)

    assert register(client, other_user_headers)["rows"] == []
    assert client.get("/register").status_code == 401
    assert client.get("/register/export.pdf").status_code == 401
