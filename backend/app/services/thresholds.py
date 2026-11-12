"""Seuils fiscaux : franchise de TVA, plafonds du régime micro, cumuls par canal (DAC7).

Fonctions pures. Les seuils viennent toujours des réglages de l'utilisateur.
"""

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date

from app.models.settings import Settings
from app.services.margin import ratio_bp


@dataclass(frozen=True)
class Gauge:
    """Position du chiffre d'affaires de l'année par rapport à un seuil."""

    key: str
    label: str
    basis: str  # ce qui est compté : « CA total » ou « CA services »
    revenue: int
    limit: int
    percent_bp: int  # revenue / limit, en points de base (7000 = 70 %)
    alert_percent: int | None  # plus haut palier d'alerte atteint (70, 90 ou 100)
    upper_limit: int | None = None  # seuil majoré de TVA
    upper_exceeded: bool = False
    prorated: bool = False  # plafond réduit au prorata l'année de création


@dataclass(frozen=True)
class ChannelTotals:
    channel: str
    sales_count: int
    revenue: int
    net: int
    dac7_alert: bool  # la plateforme déclare le vendeur au fisc à partir de ces cumuls


def days_in_year(year: int) -> int:
    return (date(year + 1, 1, 1) - date(year, 1, 1)).days


def prorated_ceiling(ceiling: int, activity_start: date | None, year: int) -> int:
    """Plafond micro de l'année : réduit au prorata des jours d'activité l'année de création.

    Activité démarrée le 01/10/2026 : 92 jours sur 365. Arrondi au centime inférieur.
    """
    if activity_start is None or activity_start.year != year:
        return ceiling
    active_days = (date(year, 12, 31) - activity_start).days + 1
    return ceiling * active_days // days_in_year(year)


def alert_level(revenue: int, limit: int, percents: Iterable[int]) -> int | None:
    """Plus haut palier d'alerte atteint (en %), ou None en dessous du premier."""
    reached = [percent for percent in percents if revenue * 100 >= limit * percent]
    return max(reached, default=None)


def _gauge(
    key: str,
    label: str,
    basis: str,
    revenue: int,
    limit: int,
    percents: list[int],
    *,
    upper_limit: int | None = None,
    prorated: bool = False,
) -> Gauge:
    return Gauge(
        key=key,
        label=label,
        basis=basis,
        revenue=revenue,
        limit=limit,
        percent_bp=ratio_bp(revenue, limit) or 0,
        alert_percent=alert_level(revenue, limit, percents),
        upper_limit=upper_limit,
        upper_exceeded=upper_limit is not None and revenue > upper_limit,
        prorated=prorated,
    )


def compute_gauges(
    settings: Settings, *, goods_revenue: int, services_revenue: int, year: int
) -> list[Gauge]:
    """Jauges de l'année civile.

    Activité mixte : les seuils « vente » se comparent au chiffre d'affaires total (ventes +
    services), les seuils « services » à la seule part services. Le prorata de l'année de
    création s'applique aux plafonds micro, pas aux seuils de TVA.
    """
    total = goods_revenue + services_revenue
    percents = list(settings.threshold_alert_percents)
    start = settings.activity_start_date
    micro_goods = prorated_ceiling(settings.micro_ceiling_goods, start, year)
    micro_services = prorated_ceiling(settings.micro_ceiling_services, start, year)
    return [
        _gauge(
            "vat_goods",
            "Franchise de TVA — ventes",
            "CA total",
            total,
            settings.vat_threshold_goods,
            percents,
            upper_limit=settings.vat_threshold_goods_upper,
        ),
        _gauge(
            "vat_services",
            "Franchise de TVA — services",
            "CA services",
            services_revenue,
            settings.vat_threshold_services,
            percents,
            upper_limit=settings.vat_threshold_services_upper,
        ),
        _gauge(
            "micro_goods",
            "Plafond micro — ventes",
            "CA total",
            total,
            micro_goods,
            percents,
            prorated=micro_goods != settings.micro_ceiling_goods,
        ),
        _gauge(
            "micro_services",
            "Plafond micro — services",
            "CA services",
            services_revenue,
            micro_services,
            percents,
            prorated=micro_services != settings.micro_ceiling_services,
        ),
    ]


def channel_totals(
    sales: Iterable[tuple[str, int, int]], settings: Settings
) -> list[ChannelTotals]:
    """Cumul annuel par canal de vente, du plus rentable au moins rentable.

    `sales` : (canal, chiffre d'affaires, net) de chaque vente de l'année.
    Alerte DAC7 dès que le canal atteint le montant ou le nombre de ventes des réglages.
    """
    sums: dict[str, list[int]] = {}
    for channel, revenue, net in sales:
        totals = sums.setdefault(channel, [0, 0, 0])
        totals[0] += 1
        totals[1] += revenue
        totals[2] += net
    channels = [
        ChannelTotals(
            channel=channel,
            sales_count=count,
            revenue=revenue,
            net=net,
            dac7_alert=(
                revenue >= settings.dac7_amount_threshold
                or count >= settings.dac7_sales_count_threshold
            ),
        )
        for channel, (count, revenue, net) in sums.items()
    ]
    return sorted(channels, key=lambda totals: (-totals.net, totals.channel))
