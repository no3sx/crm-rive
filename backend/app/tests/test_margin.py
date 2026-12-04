from dataclasses import replace
from datetime import date, timedelta

import pytest

from app.models.settings import Settings
from app.services.margin import (
    Rates,
    break_even_price,
    compute_levies,
    compute_sale_margin,
    goods_rates,
    simulate_purchase,
)
from app.services.settings import DEFAULT_SETTINGS

ACRE_END = DEFAULT_SETTINGS["acre_end_date"]
AFTER_ACRE = ACRE_END + timedelta(days=1)


def make_settings(**overrides: object) -> Settings:
    """Réglages par défaut, sans passer par la base."""
    return Settings(**(DEFAULT_SETTINGS | overrides))


@pytest.fixture
def withholding_settings() -> Settings:
    """Les deux cas de référence se font versement libératoire activé."""
    return make_settings(income_tax_withholding_enabled=True)


# --- Cas de référence (docs/business-rules.md) : achat 1 400 €, frais 200 €, vente 2 400 € ---


def test_example_case_without_acre(withholding_settings: Settings) -> None:
    rates = goods_rates(withholding_settings, AFTER_ACRE)
    margin = compute_sale_margin(
        sale_price=2_400_00, purchase_price=1_400_00, expenses_total=200_00, rates=rates
    )

    assert rates.total_bp == 1340  # 13,4 %
    assert margin.levies.total == 321_60
    assert margin.net == 478_40


def test_example_case_with_acre(withholding_settings: Settings) -> None:
    rates = goods_rates(withholding_settings, date(2026, 12, 1))
    margin = compute_sale_margin(
        sale_price=2_400_00, purchase_price=1_400_00, expenses_total=200_00, rates=rates
    )

    assert rates.total_bp == 1040  # 10,4 %
    assert margin.levies.total == 249_60
    assert margin.net == 550_40


# --- Choix des taux ---


def test_acre_applies_until_its_end_date_included() -> None:
    settings = make_settings()

    assert goods_rates(settings, ACRE_END).social_bp == 930
    assert goods_rates(settings, AFTER_ACRE).social_bp == 1230


def test_no_acre_when_it_is_not_configured() -> None:
    assert goods_rates(make_settings(acre_end_date=None), date(2026, 12, 1)).social_bp == 1230
    no_rate = make_settings(acre_rate_social_goods_bp=None)
    assert goods_rates(no_rate, date(2026, 12, 1)).social_bp == 1230


def test_income_tax_is_zero_without_withholding() -> None:
    """Réglage par défaut de l'utilisateur : net affiché « hors impôt sur le revenu »."""
    rates = goods_rates(make_settings(), date(2026, 12, 1))
    margin = compute_sale_margin(
        sale_price=2_400_00, purchase_price=1_400_00, expenses_total=200_00, rates=rates
    )

    assert rates == Rates(social_bp=930, income_tax_bp=0, training_bp=10)
    assert margin.levies.income_tax == 0
    assert margin.levies.total == 225_60  # 9,4 %
    assert margin.net == 574_40


def test_rates_come_from_settings_not_from_the_code() -> None:
    settings = make_settings(
        rate_social_goods_bp=1500,
        rate_income_tax_goods_bp=200,
        rate_training_goods_bp=30,
        income_tax_withholding_enabled=True,
    )

    assert goods_rates(settings, AFTER_ACRE) == Rates(1500, 200, 30)


# --- Prélèvements ---

RATES = Rates(social_bp=1230, income_tax_bp=100, training_bp=10)


def test_levies_detail() -> None:
    levies = compute_levies(2_400_00, RATES)

    assert (levies.social, levies.income_tax, levies.training) == (295_20, 24_00, 2_40)
    assert levies.total == 321_60


def test_levies_are_rounded_to_the_nearest_cent() -> None:
    # 33,33 € : 4,09959 → 4,10 ; 0,3333 → 0,33 ; 0,03333 → 0,03
    assert compute_levies(33_33, RATES).total == 410 + 33 + 3
    # 0,05 € × 10 % = 0,005 € : la demie s'arrondit au centime supérieur
    assert compute_levies(5, Rates(social_bp=1000, income_tax_bp=0, training_bp=0)).social == 1


def test_levies_apply_to_revenue_not_to_margin() -> None:
    """Vente à perte : les cotisations restent dues sur le prix de vente."""
    margin = compute_sale_margin(sale_price=1_000_00, purchase_price=1_200_00, rates=RATES)

    assert margin.levies.total == 134_00
    assert margin.net == -334_00
    assert margin.net_margin_bp == -3340
    assert margin.yield_bp == -2783  # −334 / 1 200 = −27,83 %


# --- Net d'une vente ---


def test_shipping_charged_is_part_of_the_revenue() -> None:
    margin = compute_sale_margin(
        sale_price=2_400_00,
        shipping_charged=100_00,
        shipping_cost=80_00,
        platform_fees=120_00,
        purchase_price=1_400_00,
        expenses_total=200_00,
        rates=RATES,
    )

    assert margin.revenue == 2_500_00
    assert margin.levies.total == 335_00  # 13,4 % de 2 500 €
    assert margin.cost_price == 1_600_00
    assert margin.net == 2_500_00 - 335_00 - 1_600_00 - 120_00 - 80_00


def test_ratios_and_days_in_stock() -> None:
    margin = compute_sale_margin(
        sale_price=2_400_00,
        purchase_price=1_400_00,
        expenses_total=200_00,
        rates=RATES,
        purchase_date=date(2026, 11, 2),
        sale_date=date(2026, 12, 17),
    )

    assert margin.net_margin_bp == 1993  # 478,40 / 2 400 = 19,93 %
    assert margin.yield_bp == 2990  # 478,40 / 1 600 = 29,90 %
    assert margin.days_in_stock == 45


def test_ratios_are_undefined_without_revenue_or_cost() -> None:
    free_item = compute_sale_margin(sale_price=100_00, purchase_price=0, rates=RATES)
    given_away = compute_sale_margin(sale_price=0, purchase_price=100_00, rates=RATES)

    assert free_item.yield_bp is None
    assert given_away.net_margin_bp is None
    assert free_item.days_in_stock is None


def test_frozen_rates_keep_the_net_stable_when_settings_change() -> None:
    """Les taux sont passés au calcul : changer les réglages ne touche pas une vente enregistrée."""
    settings = make_settings()
    frozen = goods_rates(settings, date(2026, 12, 1))
    settings.rate_training_goods_bp = 50
    settings.acre_rate_social_goods_bp = 1100

    margin = compute_sale_margin(sale_price=2_400_00, purchase_price=1_600_00, rates=frozen)

    assert margin.net == 574_40


# --- Simulateur avant achat ---


def test_simulation_returns_net_and_max_purchase_price() -> None:
    simulation = simulate_purchase(
        purchase_price=1_400_00,
        estimated_expenses=200_00,
        resale_price=2_400_00,
        rates=RATES,
        min_net_target=300_00,
    )

    assert simulation.margin.net == 478_40
    # 2 400 − 321,60 de prélèvements − 200 de frais − 300 d'objectif
    assert simulation.max_purchase_price == 1_578_40


def test_buying_at_the_max_price_hits_the_target_exactly() -> None:
    inputs = {
        "estimated_expenses": 137_33,
        "resale_price": 1_899_99,
        "shipping_charged": 49_90,
        "platform_fees": 95_00,
        "shipping_cost": 62_10,
        "rates": RATES,
        "min_net_target": 300_00,
    }
    max_price = simulate_purchase(purchase_price=900_00, **inputs).max_purchase_price

    assert max_price is not None
    assert simulate_purchase(purchase_price=max_price, **inputs).margin.net == 300_00
    assert simulate_purchase(purchase_price=max_price + 1, **inputs).margin.net == 299_99


def test_max_purchase_price_does_not_depend_on_the_price_entered() -> None:
    base = simulate_purchase(
        purchase_price=500_00, resale_price=2_000_00, rates=RATES, min_net_target=300_00
    )
    other = simulate_purchase(
        purchase_price=1_900_00, resale_price=2_000_00, rates=RATES, min_net_target=300_00
    )

    assert base.max_purchase_price == other.max_purchase_price == 1_432_00


def test_target_out_of_reach() -> None:
    simulation = simulate_purchase(
        purchase_price=50_00, resale_price=200_00, rates=RATES, min_net_target=300_00
    )

    assert simulation.max_purchase_price is None
    assert simulation.margin.net == 200_00 - 26_80 - 50_00


def test_rates_are_immutable() -> None:
    with pytest.raises(AttributeError):
        RATES.social_bp = 0  # type: ignore[misc]
    assert replace(RATES, social_bp=930).total_bp == 1040


# --- Prix point mort ---


def test_break_even_price() -> None:
    # 1 847,58 € : 247,58 € de prélèvements (13,4 %) et 1 600 € de revient, net = 0.
    assert break_even_price(1_600_00, RATES) == 1_847_58
    assert break_even_price(0, RATES) == 0
    assert break_even_price(1_600_00, RATES, platform_fees=100_00, shipping_cost=50_00) == (
        break_even_price(1_750_00, RATES)
    )


def test_break_even_price_is_the_smallest_price_with_a_non_negative_net() -> None:
    for cost in (1, 99, 1_00, 333_33, 1_600_00, 12_345_67):
        price = break_even_price(cost, RATES)
        assert price is not None
        at = compute_sale_margin(sale_price=price, purchase_price=cost, rates=RATES)
        below = compute_sale_margin(sale_price=price - 1, purchase_price=cost, rates=RATES)
        assert at.net >= 0, cost
        assert below.net < 0, cost


def test_no_break_even_price_when_levies_take_everything() -> None:
    assert (
        break_even_price(100_00, Rates(social_bp=9_000, income_tax_bp=1_000, training_bp=0)) is None
    )
