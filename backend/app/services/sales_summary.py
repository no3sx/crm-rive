"""Totaux mensuels des ventes. Fonctions pures, sans lecture en base."""

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date

from app.services.margin import SaleMargin


@dataclass
class MonthTotals:
    month: str  # AAAA-MM
    sales_count: int = 0
    revenue: int = 0
    levies: int = 0
    sales_net: int = 0
    general_expenses: int = 0

    @property
    def net(self) -> int:
        """Net du mois : les frais généraux, absents du net par vente, sont déduits ici."""
        return self.sales_net - self.general_expenses


def month_key(day: date) -> str:
    return f"{day.year:04d}-{day.month:02d}"


def monthly_totals(
    sales: Iterable[tuple[date, SaleMargin]],
    general_expenses: Iterable[tuple[date, int]] = (),
) -> list[MonthTotals]:
    """Regroupe ventes et frais généraux par mois civil, du plus récent au plus ancien.

    `sales` : (date de vente, marge calculée) ; `general_expenses` : (date, montant en centimes).
    Un mois sans vente mais avec des frais généraux apparaît, avec un net négatif.
    """
    months: dict[str, MonthTotals] = {}

    def month_of(day: date) -> MonthTotals:
        key = month_key(day)
        return months.setdefault(key, MonthTotals(month=key))

    for sale_date, margin in sales:
        totals = month_of(sale_date)
        totals.sales_count += 1
        totals.revenue += margin.revenue
        totals.levies += margin.levies.total
        totals.sales_net += margin.net
    for expense_date, amount in general_expenses:
        month_of(expense_date).general_expenses += amount
    return sorted(months.values(), key=lambda totals: totals.month, reverse=True)
