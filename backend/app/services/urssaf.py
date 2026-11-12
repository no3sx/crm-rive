"""Rappel de déclaration URSSAF : période à déclarer, échéance, chiffre d'affaires à reporter.

Fonctions pures. Règles appliquées (à confirmer sur l'espace URSSAF de l'utilisateur) :
- déclaration mensuelle : le mois se déclare avant la fin du mois suivant ;
- déclaration trimestrielle : le trimestre se déclare avant la fin du mois suivant ;
- première déclaration après la création : elle couvre une période plus longue (au moins
  90 jours) — le mois de début et les trois suivants en mensuel, le trimestre de début et le
  suivant en trimestriel.
"""

from calendar import monthrange
from dataclasses import dataclass
from datetime import date, timedelta

from app.models.enums import UrssafFrequency
from app.models.settings import Settings
from app.services.margin import round_div


@dataclass(frozen=True)
class DeclarationPeriod:
    start: date
    end: date
    due: date  # dernier jour pour déclarer


@dataclass(frozen=True)
class UrssafReminder:
    period: DeclarationPeriod
    frequency: UrssafFrequency
    period_complete: bool  # la période est terminée : la déclaration peut être faite
    days_left: int  # jours restants avant l'échéance
    goods_revenue: int
    services_revenue: int
    estimated_goods_contributions: int
    # None quand un taux manque (taux BNC non renseigné, ou prestations BIC sans taux en base).
    estimated_services_contributions: int | None


def _month_end(year: int, month: int) -> date:
    return date(year, month, monthrange(year, month)[1])


def _shift(year: int, month: int, months: int) -> tuple[int, int]:
    index = year * 12 + (month - 1) + months
    return index // 12, index % 12 + 1


def _regular_period(day: date, frequency: UrssafFrequency) -> DeclarationPeriod:
    """Période ordinaire (mois ou trimestre civil) qui contient `day`."""
    if frequency is UrssafFrequency.MENSUELLE:
        first_month = last_month = day.month
    else:
        first_month = (day.month - 1) // 3 * 3 + 1
        last_month = first_month + 2
    return DeclarationPeriod(
        start=date(day.year, first_month, 1),
        end=_month_end(day.year, last_month),
        due=_month_end(*_shift(day.year, last_month, 1)),
    )


def first_period(activity_start: date, frequency: UrssafFrequency) -> DeclarationPeriod:
    """Première déclaration après la création : période allongée."""
    if frequency is UrssafFrequency.MENSUELLE:
        end_year, end_month = _shift(activity_start.year, activity_start.month, 3)
    else:
        quarter_end = _regular_period(activity_start, frequency).end
        end_year, end_month = _shift(quarter_end.year, quarter_end.month, 3)
    return DeclarationPeriod(
        start=activity_start,
        end=_month_end(end_year, end_month),
        due=_month_end(*_shift(end_year, end_month, 1)),
    )


def next_declaration(
    today: date, frequency: UrssafFrequency, activity_start: date | None
) -> DeclarationPeriod:
    """Prochaine déclaration à faire : la plus ancienne période dont l'échéance n'est pas passée."""
    first = first_period(activity_start, frequency) if activity_start else None
    if first is not None and today <= first.due:
        return first
    # On part d'assez loin en arrière pour retrouver une période échue mais encore déclarable.
    period = _regular_period(today - timedelta(days=125), frequency)
    while period.due < today or (first is not None and period.start <= first.end):
        period = _regular_period(period.end + timedelta(days=1), frequency)
    return period


def bnc_contribution(amount: int, on: date, settings: Settings) -> int | None:
    """Cotisations estimées sur une prestation BNC. None si le taux n'est pas renseigné."""
    acre_applies = (
        settings.acre_end_date is not None
        and settings.acre_rate_social_bnc_bp is not None
        and on <= settings.acre_end_date
    )
    rate = settings.acre_rate_social_bnc_bp if acre_applies else settings.rate_social_bnc_bp
    if rate is None:
        return None
    if settings.income_tax_withholding_enabled:
        rate += settings.rate_income_tax_bnc_bp
    return round_div(amount * rate, 10_000)


def build_reminder(
    *,
    today: date,
    settings: Settings,
    period: DeclarationPeriod,
    goods_revenue: int,
    goods_contributions: int,
    services: list[tuple[int, int | None]],
) -> UrssafReminder:
    """`services` : (montant, cotisations estimées ou None) de chaque prestation de la période."""
    estimates = [estimate for _, estimate in services]
    return UrssafReminder(
        period=period,
        frequency=settings.urssaf_frequency,
        period_complete=today > period.end,
        days_left=(period.due - today).days,
        goods_revenue=goods_revenue,
        services_revenue=sum(amount for amount, _ in services),
        estimated_goods_contributions=goods_contributions,
        estimated_services_contributions=(
            None if any(estimate is None for estimate in estimates) else sum(estimates)  # type: ignore[arg-type]
        ),
    )
