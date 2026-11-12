from datetime import date

from app.models.enums import UrssafFrequency
from app.models.settings import Settings
from app.services.settings import DEFAULT_SETTINGS
from app.services.urssaf import (
    DeclarationPeriod,
    bnc_contribution,
    build_reminder,
    first_period,
    next_declaration,
)

MONTHLY = UrssafFrequency.MENSUELLE
QUARTERLY = UrssafFrequency.TRIMESTRIELLE
START = date(2026, 10, 1)


def make_settings(**overrides: object) -> Settings:
    return Settings(**(DEFAULT_SETTINGS | overrides))


# --- Première déclaration après la création ---


def test_first_monthly_declaration_covers_the_start_month_and_the_three_next() -> None:
    assert first_period(START, MONTHLY) == DeclarationPeriod(
        start=date(2026, 10, 1), end=date(2027, 1, 31), due=date(2027, 2, 28)
    )
    # Exemple publié : début le 6 mars, première déclaration de mars à juin avant le 31 juillet.
    assert first_period(date(2026, 3, 6), MONTHLY) == DeclarationPeriod(
        start=date(2026, 3, 6), end=date(2026, 6, 30), due=date(2026, 7, 31)
    )


def test_first_quarterly_declaration_covers_two_quarters() -> None:
    assert first_period(START, QUARTERLY) == DeclarationPeriod(
        start=date(2026, 10, 1), end=date(2027, 3, 31), due=date(2027, 4, 30)
    )
    assert first_period(date(2027, 2, 14), QUARTERLY) == DeclarationPeriod(
        start=date(2027, 2, 14), end=date(2027, 6, 30), due=date(2027, 7, 31)
    )


# --- Prochaine déclaration ---


def test_first_period_is_the_next_declaration_until_its_due_date() -> None:
    first = first_period(START, MONTHLY)

    assert next_declaration(date(2026, 11, 12), MONTHLY, START) == first
    assert next_declaration(date(2027, 2, 28), MONTHLY, START) == first  # échéance incluse


def test_regular_monthly_periods_follow_the_first_one() -> None:
    assert next_declaration(date(2027, 3, 1), MONTHLY, START) == DeclarationPeriod(
        start=date(2027, 2, 1), end=date(2027, 2, 28), due=date(2027, 3, 31)
    )
    assert next_declaration(date(2027, 4, 1), MONTHLY, START) == DeclarationPeriod(
        start=date(2027, 3, 1), end=date(2027, 3, 31), due=date(2027, 4, 30)
    )


def test_regular_monthly_periods_without_start_date() -> None:
    assert next_declaration(date(2027, 6, 15), MONTHLY, None) == DeclarationPeriod(
        start=date(2027, 5, 1), end=date(2027, 5, 31), due=date(2027, 6, 30)
    )
    # Décembre se déclare en janvier de l'année suivante.
    assert next_declaration(date(2027, 1, 10), MONTHLY, None) == DeclarationPeriod(
        start=date(2026, 12, 1), end=date(2026, 12, 31), due=date(2027, 1, 31)
    )
    # Année bissextile : janvier 2028 se déclare avant le 29 février.
    assert next_declaration(date(2028, 2, 10), MONTHLY, None).due == date(2028, 2, 29)


def test_regular_quarterly_periods() -> None:
    first_quarter = DeclarationPeriod(
        start=date(2027, 1, 1), end=date(2027, 3, 31), due=date(2027, 4, 30)
    )
    assert next_declaration(date(2027, 4, 15), QUARTERLY, None) == first_quarter
    assert next_declaration(date(2027, 5, 10), QUARTERLY, None) == DeclarationPeriod(
        start=date(2027, 4, 1), end=date(2027, 6, 30), due=date(2027, 7, 31)
    )
    # Après la première déclaration trimestrielle (jusqu'au 31/03/2027), le 2e trimestre.
    assert next_declaration(date(2027, 5, 1), QUARTERLY, START).start == date(2027, 4, 1)
    assert next_declaration(date(2027, 1, 20), QUARTERLY, None) == DeclarationPeriod(
        start=date(2026, 10, 1), end=date(2026, 12, 31), due=date(2027, 1, 31)
    )


# --- Estimation des cotisations BNC ---


def test_bnc_contribution_uses_acre_then_normal_rate() -> None:
    settings = make_settings()

    assert bnc_contribution(1_000_00, date(2027, 9, 30), settings) == 192_00  # 19,2 %
    assert bnc_contribution(1_000_00, date(2027, 10, 1), settings) == 256_00  # 25,6 %


def test_bnc_contribution_adds_income_tax_with_withholding() -> None:
    settings = make_settings(income_tax_withholding_enabled=True)

    assert bnc_contribution(1_000_00, date(2026, 11, 1), settings) == 214_00  # 19,2 % + 2,2 %


def test_bnc_contribution_is_unknown_without_a_rate() -> None:
    assert (
        bnc_contribution(1_000_00, date(2028, 1, 1), make_settings(rate_social_bnc_bp=None)) is None
    )
    no_acre_rate = make_settings(acre_rate_social_bnc_bp=None)
    assert bnc_contribution(1_000_00, date(2026, 11, 1), no_acre_rate) == 256_00


# --- Rappel ---


def test_reminder_separates_goods_and_services() -> None:
    period = first_period(START, MONTHLY)

    reminder = build_reminder(
        today=date(2026, 11, 12),
        settings=make_settings(),
        period=period,
        goods_revenue=2_900_00,
        goods_contributions=272_60,
        services=[(3_000_00, 576_00), (1_000_00, 192_00)],
    )

    assert reminder.period_complete is False
    assert reminder.days_left == 108
    assert (reminder.goods_revenue, reminder.services_revenue) == (2_900_00, 4_000_00)
    assert reminder.estimated_goods_contributions == 272_60
    assert reminder.estimated_services_contributions == 768_00
    assert reminder.frequency is MONTHLY


def test_reminder_once_the_period_is_over() -> None:
    period = first_period(START, MONTHLY)

    reminder = build_reminder(
        today=date(2027, 2, 21),
        settings=make_settings(),
        period=period,
        goods_revenue=0,
        goods_contributions=0,
        services=[(500_00, None), (200_00, 38_40)],
    )

    assert reminder.period_complete is True
    assert reminder.days_left == 7
    assert reminder.services_revenue == 700_00
    # Une prestation sans taux connu : pas d'estimation plutôt qu'un total faux.
    assert reminder.estimated_services_contributions is None
