from datetime import date, timedelta

from app.services.alerts import (
    Alert,
    dac7_alerts,
    sort_alerts,
    stock_alert,
    stock_suggestion,
    threshold_alerts,
    urssaf_alert,
)
from app.services.margin import Rates
from app.services.settings import DEFAULT_SETTINGS
from app.services.thresholds import ChannelTotals, Gauge
from app.services.urssaf import DeclarationPeriod, UrssafReminder

TODAY = date(2026, 11, 12)
RATES = Rates(social_bp=930, income_tax_bp=0, training_bp=10)  # 9,4 %
DAYS = DEFAULT_SETTINGS["stock_alert_days"]


def suggest(days_listed: int | None, listed_price: int | None = 2_400_00, cost: int = 1_600_00):
    return stock_suggestion(
        listed_at=None if days_listed is None else TODAY - timedelta(days=days_listed),
        listed_price=listed_price,
        cost_price=cost,
        today=TODAY,
        alert_days=DAYS,
        rates=RATES,
    )


# --- Stock qui ne tourne pas ---


def test_no_stock_alert_before_the_first_level() -> None:
    assert suggest(44) is None
    assert suggest(None) is None


def test_first_levels_suggest_ten_percent_off_the_current_listed_price() -> None:
    first = suggest(45)
    second = suggest(75, listed_price=2_160_00)  # la première baisse a été appliquée

    assert (first.level_days, first.suggested_price, first.is_last_level) == (45, 2_160_00, False)
    assert (second.level_days, second.suggested_price) == (75, 1_944_00)
    assert suggest(74).level_days == 45
    assert suggest(45, listed_price=99_95).suggested_price == 89_95  # 9,995 € arrondi à 10,00 €


def test_last_level_suggests_the_break_even_price_not_the_cost_price() -> None:
    suggestion = suggest(90)

    assert (suggestion.level_days, suggestion.is_last_level) == (90, True)
    # 1 766,01 € : à ce prix, 166,01 € de prélèvements et 1 600 € de revient, net = 0.
    assert suggestion.suggested_price == 1_766_01
    assert suggest(400, listed_price=None).suggested_price == 1_766_01


def test_no_price_suggestion_without_a_listed_price() -> None:
    suggestion = suggest(50, listed_price=None)

    assert suggestion.level_days == 45
    assert suggestion.suggested_price is None


def test_stock_levels_come_from_settings() -> None:
    suggestion = stock_suggestion(
        listed_at=TODAY - timedelta(days=20),
        listed_price=1_000_00,
        cost_price=500_00,
        today=TODAY,
        alert_days=[30, 10],
        rates=RATES,
    )

    assert (suggestion.level_days, suggestion.suggested_price) == (10, 900_00)


def test_stock_alert_messages() -> None:
    drop = stock_alert(7, "Togo Marsala", suggest(45))
    break_even = stock_alert(7, "Togo Marsala", suggest(90))
    no_price = stock_alert(7, "Togo Marsala", suggest(50, listed_price=None))

    assert drop == Alert(
        kind="stock",
        severity="info",
        title="Togo Marsala",
        message="En vente depuis 45 jours. Baisse suggérée de 10 % : 2 160 €.",
        item_id=7,
    )
    assert break_even.severity == "warning"
    assert break_even.message == (
        "En vente depuis 90 jours. Prix point mort : 1 766,01 € (net = 0)."
    )
    assert "Aucun prix affiché" in no_price.message


# --- Seuils ---


def gauge(**overrides: object) -> Gauge:
    values = {
        "key": "vat_goods",
        "label": "Franchise de TVA — ventes",
        "basis": "CA total",
        "revenue": 60_000_00,
        "limit": 85_000_00,
        "percent_bp": 7059,
        "alert_percent": 70,
        "upper_limit": 93_500_00,
    }
    return Gauge(**(values | overrides))


def test_threshold_alerts() -> None:
    alerts = threshold_alerts(
        [
            gauge(),
            gauge(key="vat_services", alert_percent=None),
            gauge(
                key="micro_goods",
                revenue=52_000_00,
                limit=51_192_32,
                alert_percent=100,
                upper_limit=None,
                prorated=True,
            ),
            gauge(revenue=94_000_00, alert_percent=100, upper_exceeded=True),
        ]
    )

    assert [(alert.severity, alert.message) for alert in alerts] == [
        ("warning", "70 % du seuil : 60 000 € de CA total pour 85 000 €."),
        (
            "critical",
            "Seuil atteint : 52 000 € de CA total pour 51 192,32 € "
            "(plafond au prorata de la première année).",
        ),
        (
            "critical",
            "Seuil majoré dépassé : 94 000 € de CA total pour 93 500 €. "
            "La TVA est due dès le dépassement.",
        ),
    ]


def test_dac7_alerts() -> None:
    alerts = dac7_alerts(
        [
            ChannelTotals("leboncoin", 3, 2_400_00, 574_40, True),
            ChannelTotals("selency", 1, 500_00, 353_00, False),
        ]
    )

    assert len(alerts) == 1
    assert alerts[0].title == "DAC7 — leboncoin"
    assert alerts[0].message.startswith("3 ventes et 2 400 € cette année sur ce canal")


# --- URSSAF ---


def reminder(today: date) -> UrssafReminder:
    period = DeclarationPeriod(date(2026, 10, 1), date(2027, 1, 31), date(2027, 2, 28))
    return UrssafReminder(
        period=period,
        frequency=DEFAULT_SETTINGS["urssaf_frequency"],
        period_complete=today > period.end,
        days_left=(period.due - today).days,
        goods_revenue=2_900_00,
        services_revenue=4_000_00,
        estimated_goods_contributions=272_60,
        estimated_services_contributions=768_00,
    )


def test_no_urssaf_alert_while_the_period_is_running() -> None:
    assert urssaf_alert(reminder(date(2027, 1, 31))) is None


def test_urssaf_alert_once_the_period_is_over() -> None:
    early = urssaf_alert(reminder(date(2027, 2, 1)))
    late = urssaf_alert(reminder(date(2027, 2, 21)))
    last_day = urssaf_alert(reminder(date(2027, 2, 27)))

    assert early.severity == "info"
    assert early.message == (
        "À faire avant le 28 févr. 2027 (27 jours restants) : 6 900 € à déclarer, "
        "dont 2 900 € de ventes et 4 000 € de services."
    )
    assert late.severity == "warning"
    assert "(1 jour restant)" in last_day.message


def test_alerts_are_sorted_by_severity() -> None:
    alerts = [
        Alert("stock", "info", "a", ""),
        Alert("seuil", "critical", "b", ""),
        Alert("stock", "warning", "c", ""),
        Alert("dac7", "info", "d", ""),
    ]

    assert [alert.title for alert in sort_alerts(alerts)] == ["b", "c", "a", "d"]
