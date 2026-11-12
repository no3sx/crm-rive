"""Alertes du tableau de bord : seuils, DAC7, stock qui ne tourne pas, déclaration URSSAF.

Fonctions pures : elles reçoivent des valeurs déjà calculées et rédigent les messages.
"""

from dataclasses import dataclass
from datetime import date

from app.services.formatting import euros, short_date
from app.services.margin import Rates, break_even_price, round_div
from app.services.thresholds import ChannelTotals, Gauge
from app.services.urssaf import UrssafReminder

PRICE_DROP_BP = 1000  # baisse suggérée : −10 % du prix affiché courant

SEVERITY_ORDER = {"critical": 0, "warning": 1, "info": 2}


@dataclass(frozen=True)
class Alert:
    kind: str  # seuil | dac7 | stock | urssaf
    severity: str  # critical | warning | info
    title: str
    message: str
    item_id: int | None = None


@dataclass(frozen=True)
class StockSuggestion:
    days_listed: int
    level_days: int  # palier atteint (45, 75 ou 90 jours)
    is_last_level: bool
    suggested_price: int | None  # None sans prix affiché, ou si aucun prix n'atteint le point mort


def stock_suggestion(
    *,
    listed_at: date | None,
    listed_price: int | None,
    cost_price: int,
    today: date,
    alert_days: list[int],
    rates: Rates,
) -> StockSuggestion | None:
    """Suggestion de prix pour une pièce « en vente » depuis trop longtemps.

    Aux paliers intermédiaires : −10 % sur le prix affiché courant. Au dernier palier : le prix
    point mort (net = 0), pas le prix de revient brut.
    """
    levels = sorted(alert_days)
    if listed_at is None or not levels:
        return None
    days_listed = (today - listed_at).days
    reached = [level for level in levels if days_listed >= level]
    if not reached:
        return None
    is_last = reached[-1] == levels[-1]
    if is_last:
        suggested = break_even_price(cost_price, rates)
    elif listed_price is None:
        suggested = None
    else:
        suggested = listed_price - round_div(listed_price * PRICE_DROP_BP, 10_000)
    return StockSuggestion(
        days_listed=days_listed,
        level_days=reached[-1],
        is_last_level=is_last,
        suggested_price=suggested,
    )


def stock_alert(item_id: int, title: str, suggestion: StockSuggestion) -> Alert:
    since = f"En vente depuis {suggestion.days_listed} jours."
    if suggestion.is_last_level:
        advice = (
            f" Prix point mort : {euros(suggestion.suggested_price)} (net = 0)."
            if suggestion.suggested_price is not None
            else ""
        )
    elif suggestion.suggested_price is not None:
        advice = f" Baisse suggérée de 10 % : {euros(suggestion.suggested_price)}."
    else:
        advice = " Aucun prix affiché : indique-le pour obtenir une suggestion de baisse."
    return Alert(
        kind="stock",
        severity="warning" if suggestion.is_last_level else "info",
        title=title,
        message=since + advice,
        item_id=item_id,
    )


def threshold_alerts(gauges: list[Gauge]) -> list[Alert]:
    alerts = []
    for gauge in gauges:
        if gauge.upper_exceeded and gauge.upper_limit is not None:
            alerts.append(
                Alert(
                    kind="seuil",
                    severity="critical",
                    title=gauge.label,
                    message=(
                        f"Seuil majoré dépassé : {euros(gauge.revenue)} de {gauge.basis} pour "
                        f"{euros(gauge.upper_limit)}. La TVA est due dès le dépassement."
                    ),
                )
            )
        elif gauge.alert_percent is not None:
            reached = gauge.alert_percent >= 100
            alerts.append(
                Alert(
                    kind="seuil",
                    severity="critical" if reached else "warning",
                    title=gauge.label,
                    message=(
                        f"{'Seuil atteint' if reached else f'{gauge.alert_percent} % du seuil'} : "
                        f"{euros(gauge.revenue)} de {gauge.basis} pour {euros(gauge.limit)}"
                        f"{' (plafond au prorata de la première année)' if gauge.prorated else ''}."
                    ),
                )
            )
    return alerts


def dac7_alerts(channels: list[ChannelTotals]) -> list[Alert]:
    return [
        Alert(
            kind="dac7",
            severity="info",
            title=f"DAC7 — {channel.channel}",
            message=(
                f"{channel.sales_count} vente{'s' if channel.sales_count > 1 else ''} et "
                f"{euros(channel.revenue)} cette année sur ce canal : la plateforme transmet "
                "tes ventes à l'administration fiscale."
            ),
        )
        for channel in channels
        if channel.dac7_alert
    ]


def urssaf_alert(reminder: UrssafReminder) -> Alert | None:
    """Alerte seulement quand la période est terminée : la déclaration peut (et doit) être faite."""
    if not reminder.period_complete:
        return None
    total = reminder.goods_revenue + reminder.services_revenue
    urgent = reminder.days_left <= 7
    return Alert(
        kind="urssaf",
        severity="warning" if urgent else "info",
        title="Déclaration URSSAF",
        message=(
            f"À faire avant le {short_date(reminder.period.due)} "
            f"({reminder.days_left} jour{'s' if reminder.days_left > 1 else ''} restant"
            f"{'s' if reminder.days_left > 1 else ''}) : {euros(total)} à déclarer, dont "
            f"{euros(reminder.goods_revenue)} de ventes et "
            f"{euros(reminder.services_revenue)} de services."
        ),
    )


def sort_alerts(alerts: list[Alert]) -> list[Alert]:
    """Les plus graves d'abord ; l'ordre d'origine est gardé à gravité égale."""
    return sorted(alerts, key=lambda alert: SEVERITY_ORDER[alert.severity])
