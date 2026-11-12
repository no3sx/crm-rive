from datetime import date

import pytest

from app.models.settings import Settings
from app.services.settings import DEFAULT_SETTINGS
from app.services.thresholds import (
    alert_level,
    channel_totals,
    compute_gauges,
    days_in_year,
    prorated_ceiling,
)


def make_settings(**overrides: object) -> Settings:
    return Settings(**(DEFAULT_SETTINGS | overrides))


def gauges_by_key(settings: Settings, goods: int, services: int, year: int) -> dict:
    gauges = compute_gauges(settings, goods_revenue=goods, services_revenue=services, year=year)
    return {gauge.key: gauge for gauge in gauges}


# --- Prorata de l'année de création ---


def test_days_in_year() -> None:
    assert days_in_year(2026) == 365
    assert days_in_year(2028) == 366


def test_ceiling_is_prorated_in_the_creation_year() -> None:
    # Activité démarrée le 01/10/2026 : 92 jours sur 365.
    assert prorated_ceiling(203_100_00, date(2026, 10, 1), 2026) == 51_192_32
    assert prorated_ceiling(83_600_00, date(2026, 10, 1), 2026) == 21_071_78
    # Démarrage le 1er janvier : année pleine.
    assert prorated_ceiling(203_100_00, date(2026, 1, 1), 2026) == 203_100_00
    # Année bissextile : 184 jours sur 366 à partir du 1er juillet.
    assert prorated_ceiling(366_00, date(2028, 7, 1), 2028) == 184_00


def test_ceiling_is_full_after_the_creation_year_or_without_start_date() -> None:
    assert prorated_ceiling(203_100_00, date(2026, 10, 1), 2027) == 203_100_00
    assert prorated_ceiling(203_100_00, None, 2026) == 203_100_00


# --- Paliers d'alerte ---


@pytest.mark.parametrize(
    ("revenue", "expected"),
    [
        (0, None),
        (69_999_99, None),
        (70_000_00, 70),
        (89_999_99, 70),
        (90_000_00, 90),
        (99_999_99, 90),
        (100_000_00, 100),
        (250_000_00, 100),
    ],
)
def test_alert_level(revenue: int, expected: int | None) -> None:
    assert alert_level(revenue, 100_000_00, [70, 90, 100]) == expected


def test_alert_levels_come_from_settings() -> None:
    assert alert_level(55_00, 100_00, [50, 80]) == 50
    assert alert_level(55_00, 100_00, []) is None


# --- Jauges ---


def test_mixed_activity_compares_goods_thresholds_to_total_revenue() -> None:
    gauges = gauges_by_key(make_settings(), goods=50_000_00, services=30_000_00, year=2027)

    # Seuils « vente » : CA total (80 000 €).
    assert gauges["vat_goods"].revenue == 80_000_00
    assert (gauges["vat_goods"].percent_bp, gauges["vat_goods"].alert_percent) == (9412, 90)
    assert gauges["micro_goods"].revenue == 80_000_00
    assert (gauges["micro_goods"].percent_bp, gauges["micro_goods"].alert_percent) == (3939, None)
    # Seuils « services » : seule part services (30 000 €).
    assert gauges["vat_services"].revenue == 30_000_00
    assert (gauges["vat_services"].percent_bp, gauges["vat_services"].alert_percent) == (8000, 70)
    assert gauges["micro_services"].revenue == 30_000_00
    assert gauges["micro_services"].percent_bp == 3589
    assert [gauge.basis for gauge in gauges.values()] == [
        "CA total",
        "CA services",
        "CA total",
        "CA services",
    ]


def test_creation_year_prorata_applies_to_micro_ceilings_only() -> None:
    gauges = gauges_by_key(make_settings(), goods=40_000_00, services=0, year=2026)

    assert gauges["micro_goods"].limit == 51_192_32
    assert gauges["micro_goods"].prorated is True
    assert gauges["micro_goods"].alert_percent == 70  # 78 % du plafond réduit
    assert gauges["micro_services"].limit == 21_071_78
    # Les seuils de TVA ne sont pas proratisés.
    assert gauges["vat_goods"].limit == 85_000_00
    assert gauges["vat_goods"].prorated is False
    assert gauges["vat_services"].limit == 37_500_00


def test_upper_vat_threshold() -> None:
    below = gauges_by_key(make_settings(), goods=93_500_00, services=0, year=2027)["vat_goods"]
    above = gauges_by_key(make_settings(), goods=93_500_01, services=0, year=2027)["vat_goods"]

    assert (below.alert_percent, below.upper_exceeded) == (100, False)
    assert (above.alert_percent, above.upper_exceeded) == (100, True)
    assert above.upper_limit == 93_500_00
    micro = gauges_by_key(make_settings(), goods=93_500_01, services=0, year=2027)["micro_goods"]
    assert micro.upper_limit is None and micro.upper_exceeded is False


def test_thresholds_come_from_settings() -> None:
    settings = make_settings(vat_threshold_goods=10_000_00, threshold_alert_percents=[50])

    gauge = gauges_by_key(settings, goods=6_000_00, services=0, year=2027)["vat_goods"]

    assert (gauge.limit, gauge.percent_bp, gauge.alert_percent) == (10_000_00, 6000, 50)


# --- Cumuls par canal et DAC7 ---


def test_channel_totals_and_dac7() -> None:
    sales = [
        ("leboncoin", 1_200_00, 300_00),
        ("selency", 500_00, 353_00),
        ("leboncoin", 800_00, 150_00),
        ("ebay", 1_999_99, -20_00),
    ]

    channels = channel_totals(sales, make_settings())

    assert [(c.channel, c.sales_count, c.revenue, c.net, c.dac7_alert) for c in channels] == [
        ("leboncoin", 2, 2_000_00, 450_00, True),  # 2 000 € atteints
        ("selency", 1, 500_00, 353_00, False),
        ("ebay", 1, 1_999_99, -20_00, False),  # un centime sous le seuil
    ]


def test_dac7_by_number_of_sales() -> None:
    cards = [("cardmarket", 5_00, 2_00)] * 30

    assert channel_totals(cards, make_settings())[0].dac7_alert is True
    assert channel_totals(cards[:29], make_settings())[0].dac7_alert is False
    relaxed = make_settings(dac7_sales_count_threshold=50)
    assert channel_totals(cards, relaxed)[0].dac7_alert is False
