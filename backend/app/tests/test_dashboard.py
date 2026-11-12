"""Tableau de bord de bout en bout : données saisies par l'API, lues au 12/11/2026."""

from datetime import date

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models import User
from app.services.dashboard import build_dashboard
from app.tests.test_items import create

Headers = dict[str, str]
TODAY = date(2026, 11, 12)


def post(client: TestClient, headers: Headers, url: str, **body: object) -> dict:
    response = client.post(url, json=body, headers=headers)
    assert response.status_code == 201, response.text
    return response.json()


@pytest.fixture
def activity(client: TestClient, auth_headers: Headers) -> dict[str, int]:
    """Deux ventes, deux pièces en stock, une annulée, des frais généraux, des prestations."""
    togo = create(client, auth_headers, title="Togo Marsala", purchase_date="2026-10-01")
    post(client, auth_headers, f"/items/{togo['id']}/expenses", type="nettoyage", amount=200_00)
    post(
        client,
        auth_headers,
        f"/items/{togo['id']}/sell",
        sale_price=2_400_00,
        sale_date="2026-11-10",
        channel="leboncoin",
    )
    chair = create(
        client,
        auth_headers,
        title="Chaise Eames",
        purchase_price=100_00,
        purchase_date="2026-10-01",
    )
    post(
        client,
        auth_headers,
        f"/items/{chair['id']}/sell",
        sale_price=500_00,
        sale_date="2026-10-20",
        channel="selency",
    )
    listed = create(
        client,
        auth_headers,
        title="Pouf Togo",
        purchase_price=300_00,
        purchase_date="2026-09-10",
        status="en_vente",
        listed_at="2026-09-20",  # 53 jours avant le 12/11
        listed_price=600_00,
    )
    bought = create(
        client, auth_headers, title="Togo gris", purchase_price=250_00, purchase_date="2026-11-01"
    )
    post(client, auth_headers, f"/items/{bought['id']}/expenses", type="transport", amount=50_00)
    cancelled = create(client, auth_headers, title="Doublon", purchase_price=999_00)
    client.request(
        "DELETE", f"/items/{cancelled['id']}", json={"note": "Doublon"}, headers=auth_headers
    )
    post(client, auth_headers, "/expenses", type="autre", amount=30_00, date="2026-11-05")
    post(client, auth_headers, "/expenses", type="autre", amount=12_00, date="2026-10-15")
    post(client, auth_headers, "/other-revenues", amount=3_000_00, date="2026-10-10")
    post(client, auth_headers, "/other-revenues", amount=1_000_00, date="2026-11-03")
    return {"listed": listed["id"]}


def test_kpis(db: Session, user: User, activity: dict[str, int]) -> None:
    dashboard = build_dashboard(db, user.id, TODAY)

    # Novembre : 574,40 € de net de vente − 30 € de frais généraux.
    assert dashboard.net_month == 544_40
    # Année : 574,40 € + 353 € − 42 € de frais généraux.
    assert dashboard.net_year == 885_40
    assert dashboard.sales_count_year == 2
    assert dashboard.average_net_per_sale == 463_70
    assert dashboard.average_days_to_sell == 30  # 40 et 19 jours
    assert dashboard.income_tax_included is False
    # Capital immobilisé : coût de revient des pièces ni vendues ni annulées.
    assert dashboard.stock_value == 300_00 + 300_00
    assert dashboard.stock_count == 2
    assert {status.value: count for status, count in dashboard.items_by_status.items()} == {
        "achete": 1,
        "en_preparation": 0,
        "chez_prestataire": 0,
        "en_vente": 1,
        "reserve": 0,
        "vendu": 2,
    }


def test_thresholds_and_channels(db: Session, user: User, activity: dict[str, int]) -> None:
    thresholds = build_dashboard(db, user.id, TODAY).thresholds

    assert (thresholds.goods_revenue, thresholds.services_revenue) == (2_900_00, 4_000_00)
    assert thresholds.total_revenue == 6_900_00
    gauges = {gauge.key: gauge for gauge in thresholds.gauges}
    assert (gauges["vat_goods"].revenue, gauges["vat_goods"].percent_bp) == (6_900_00, 812)
    assert (gauges["vat_services"].revenue, gauges["vat_services"].percent_bp) == (4_000_00, 1067)
    # Année de création : plafonds micro au prorata (92 jours sur 365).
    assert (gauges["micro_goods"].limit, gauges["micro_goods"].percent_bp) == (51_192_32, 1348)
    assert (gauges["micro_services"].limit, gauges["micro_services"].percent_bp) == (
        21_071_78,
        1898,
    )
    assert [
        (c.channel, c.sales_count, c.revenue, c.net, c.dac7_alert) for c in thresholds.channels
    ] == [
        ("leboncoin", 1, 2_400_00, 574_40, True),
        ("selency", 1, 500_00, 353_00, False),
    ]


def test_urssaf_reminder(db: Session, user: User, activity: dict[str, int]) -> None:
    reminder = build_dashboard(db, user.id, TODAY).urssaf

    # Première déclaration après la création du 01/10/2026.
    assert (reminder.period_start, reminder.period_end) == (date(2026, 10, 1), date(2027, 1, 31))
    assert reminder.due_date == date(2027, 2, 28)
    assert (reminder.period_complete, reminder.days_left) == (False, 108)
    assert (reminder.goods_revenue, reminder.services_revenue) == (2_900_00, 4_000_00)
    assert reminder.estimated_goods_contributions == 225_60 + 47_00
    assert reminder.estimated_services_contributions == 768_00  # 19,2 % de 4 000 €


def test_alerts(db: Session, user: User, activity: dict[str, int]) -> None:
    alerts = build_dashboard(db, user.id, TODAY).alerts

    assert [(alert.kind, alert.severity, alert.item_id) for alert in alerts] == [
        ("stock", "info", activity["listed"]),
        ("dac7", "info", None),
    ]
    assert alerts[0].title == "Pouf Togo"
    assert alerts[0].message == "En vente depuis 53 jours. Baisse suggérée de 10 % : 540 €."


def test_stock_alert_reaches_the_break_even_price(
    db: Session, user: User, activity: dict[str, int]
) -> None:
    later = build_dashboard(db, user.id, date(2026, 12, 19)).alerts  # 90 jours après le 20/09

    stock = next(alert for alert in later if alert.kind == "stock")
    assert stock.severity == "warning"
    # Revient 300 €, prélèvements 9,4 % : à 331,12 € le net vaut 0 ; à 331,11 €, −0,01 €.
    assert stock.message == "En vente depuis 90 jours. Prix point mort : 331,12 € (net = 0)."


def test_urssaf_alert_appears_when_the_period_is_over(
    db: Session, user: User, activity: dict[str, int]
) -> None:
    dashboard = build_dashboard(db, user.id, date(2027, 2, 22))

    urssaf = next(alert for alert in dashboard.alerts if alert.kind == "urssaf")
    assert urssaf.severity == "warning"
    assert urssaf.message.startswith("À faire avant le 28 févr. 2027 (6 jours restants) : 6 900 €")
    # En 2027, les ventes de 2026 ne comptent plus dans l'année.
    assert dashboard.net_year == 0 and dashboard.thresholds.total_revenue == 0


def test_empty_dashboard(client: TestClient, auth_headers: Headers) -> None:
    response = client.get("/dashboard", headers=auth_headers)

    assert response.status_code == 200
    body = response.json()
    assert (body["net_month"], body["net_year"], body["stock_value"]) == (0, 0, 0)
    assert body["average_net_per_sale"] is None and body["average_days_to_sell"] is None
    assert body["alerts"] == []
    assert len(body["thresholds"]["gauges"]) == 4
    assert client.get("/dashboard").status_code == 401


def test_thresholds_endpoint_and_privacy(
    client: TestClient, auth_headers: Headers, other_user_headers: Headers, activity: dict[str, int]
) -> None:
    mine = client.get("/dashboard/thresholds", headers=auth_headers).json()
    theirs = client.get("/dashboard/thresholds", headers=other_user_headers).json()

    assert mine["total_revenue"] == 6_900_00
    assert [channel["channel"] for channel in mine["channels"]] == ["leboncoin", "selency"]
    assert theirs["total_revenue"] == 0 and theirs["channels"] == []
    assert client.get("/dashboard", headers=other_user_headers).json()["stock_count"] == 0
