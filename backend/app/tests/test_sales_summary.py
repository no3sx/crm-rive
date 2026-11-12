from datetime import date

from app.services.margin import Rates, compute_sale_margin
from app.services.sales_summary import MonthTotals, month_key, monthly_totals

RATES = Rates(social_bp=1230, income_tax_bp=100, training_bp=10)


def margin(sale_price: int, purchase_price: int):
    return compute_sale_margin(sale_price=sale_price, purchase_price=purchase_price, rates=RATES)


def test_month_key() -> None:
    assert month_key(date(2026, 1, 31)) == "2026-01"
    assert month_key(date(2026, 12, 1)) == "2026-12"


def test_no_sales_no_months() -> None:
    assert monthly_totals([]) == []


def test_sales_are_grouped_by_calendar_month_most_recent_first() -> None:
    totals = monthly_totals(
        [
            (date(2026, 11, 30), margin(1_000_00, 400_00)),
            (date(2026, 12, 1), margin(2_400_00, 1_600_00)),
            (date(2026, 11, 1), margin(500_00, 100_00)),
            (date(2027, 1, 15), margin(100_00, 150_00)),
        ]
    )

    assert [month.month for month in totals] == ["2027-01", "2026-12", "2026-11"]
    november = totals[2]
    assert november.sales_count == 2
    assert november.revenue == 1_500_00
    assert november.levies == 134_00 + 67_00
    assert november.sales_net == (1_000_00 - 134_00 - 400_00) + (500_00 - 67_00 - 100_00)
    assert totals[1].sales_net == 478_40
    assert totals[0].net == 100_00 - 13_40 - 150_00  # vente à perte : net négatif


def test_general_expenses_are_deducted_from_the_month_net() -> None:
    totals = monthly_totals(
        [(date(2026, 12, 1), margin(2_400_00, 1_600_00))],
        [(date(2026, 12, 20), 30_00), (date(2026, 12, 2), 8_40), (date(2026, 10, 5), 15_00)],
    )

    assert totals == [
        MonthTotals("2026-12", 1, 2_400_00, 321_60, 478_40, 38_40),
        MonthTotals("2026-10", general_expenses=15_00),
    ]
    assert [month.net for month in totals] == [440_00, -15_00]
