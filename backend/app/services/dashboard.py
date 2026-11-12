"""Tableau de bord : lit les données de l'utilisateur et assemble indicateurs, seuils et alertes."""

from datetime import date

from sqlalchemy.orm import Session

from app.models import Sale
from app.models.enums import ActivityType, ItemStatus
from app.models.settings import Settings
from app.schemas.dashboard import (
    AlertOut,
    ChannelOut,
    DashboardOut,
    GaugeOut,
    ProjectionOut,
    ThresholdsOut,
    UrssafReminderOut,
)
from app.services import alerts, margin, thresholds, urssaf
from app.services.expenses import list_expenses
from app.services.items import list_items
from app.services.other_revenues import list_other_revenues
from app.services.projection import StockPiece, project_stock
from app.services.sale_views import sale_margin
from app.services.sales import list_sales
from app.services.sales_summary import month_key, monthly_totals
from app.services.settings import ensure_settings


def _year_bounds(today: date) -> tuple[date, date]:
    return date(today.year, 1, 1), date(today.year, 12, 31)


def _year_sales(db: Session, user_id: int, today: date) -> list[tuple[Sale, margin.SaleMargin]]:
    start, end = _year_bounds(today)
    sales = list_sales(db, user_id, date_from=start, date_to=end)
    return [(sale, sale_margin(sale)) for sale in sales]


def _thresholds(
    db: Session,
    user_id: int,
    settings: Settings,
    today: date,
    year_sales: list[tuple[Sale, margin.SaleMargin]],
) -> tuple[ThresholdsOut, list[thresholds.Gauge], list[thresholds.ChannelTotals]]:
    start, end = _year_bounds(today)
    goods = sum(computed.revenue for _, computed in year_sales)
    services = sum(
        revenue.amount for revenue in list_other_revenues(db, user_id, date_from=start, date_to=end)
    )
    gauges = thresholds.compute_gauges(
        settings, goods_revenue=goods, services_revenue=services, year=today.year
    )
    channels = thresholds.channel_totals(
        ((sale.channel, computed.revenue, computed.net) for sale, computed in year_sales), settings
    )
    out = ThresholdsOut(
        year=today.year,
        goods_revenue=goods,
        services_revenue=services,
        total_revenue=goods + services,
        gauges=[GaugeOut.model_validate(gauge) for gauge in gauges],
        channels=[ChannelOut.model_validate(channel) for channel in channels],
    )
    return out, gauges, channels


def build_thresholds(db: Session, user_id: int, today: date | None = None) -> ThresholdsOut:
    today = today or date.today()
    settings = ensure_settings(db, user_id)
    return _thresholds(db, user_id, settings, today, _year_sales(db, user_id, today))[0]


def _urssaf_reminder(
    db: Session, user_id: int, settings: Settings, today: date
) -> urssaf.UrssafReminder:
    period = urssaf.next_declaration(today, settings.urssaf_frequency, settings.activity_start_date)
    sales = list_sales(db, user_id, date_from=period.start, date_to=period.end)
    margins = [sale_margin(sale) for sale in sales]
    services = [
        (
            revenue.amount,
            urssaf.bnc_contribution(revenue.amount, revenue.date, settings)
            if revenue.activity_type is ActivityType.SERVICES_BNC
            else None,  # aucun taux BIC en base : pas d'estimation
        )
        for revenue in list_other_revenues(db, user_id, date_from=period.start, date_to=period.end)
    ]
    return urssaf.build_reminder(
        today=today,
        settings=settings,
        period=period,
        goods_revenue=sum(computed.revenue for computed in margins),
        goods_contributions=sum(computed.levies.total for computed in margins),
        services=services,
    )


def build_dashboard(db: Session, user_id: int, today: date | None = None) -> DashboardOut:
    today = today or date.today()
    settings = ensure_settings(db, user_id)
    year_start, year_end = _year_bounds(today)

    year_sales = _year_sales(db, user_id, today)
    general = [
        (expense.date, expense.amount)
        for expense in list_expenses(db, user_id, general=True)
        if year_start <= expense.date <= year_end
    ]
    months = monthly_totals(((sale.sale_date, computed) for sale, computed in year_sales), general)
    this_month = next((month for month in months if month.month == month_key(today)), None)
    sales_net = sum(computed.net for _, computed in year_sales)
    days = [
        computed.days_in_stock for _, computed in year_sales if computed.days_in_stock is not None
    ]

    # Stock : pièces ni vendues ni annulées.
    items = list_items(db, user_id)
    in_stock = [item for item in items if item.status is not ItemStatus.VENDU]
    by_status = {status: 0 for status in ItemStatus}
    for item in items:
        by_status[item.status] += 1

    def cost(item) -> int:
        return margin.cost_price(item.purchase_price, sum(e.amount for e in item.expenses))

    rates = margin.goods_rates(settings, today)
    stock_alerts = []
    for item in in_stock:
        if item.status is not ItemStatus.EN_VENTE:
            continue
        suggestion = alerts.stock_suggestion(
            listed_at=item.listed_at,
            listed_price=item.listed_price,
            cost_price=cost(item),
            today=today,
            alert_days=list(settings.stock_alert_days),
            rates=rates,
        )
        if suggestion is not None:
            stock_alerts.append(alerts.stock_alert(item.id, item.title, suggestion))

    at_listed, at_target = project_stock(
        [
            StockPiece(
                purchase_price=item.purchase_price,
                expenses_total=sum(expense.amount for expense in item.expenses),
                listed_price=item.listed_price,
                target_price=item.target_price,
            )
            for item in in_stock
        ],
        rates,
    )

    thresholds_out, gauges, channels = _thresholds(db, user_id, settings, today, year_sales)
    reminder = _urssaf_reminder(db, user_id, settings, today)
    urssaf_alert = alerts.urssaf_alert(reminder)
    all_alerts = alerts.sort_alerts(
        alerts.threshold_alerts(gauges)
        + ([urssaf_alert] if urssaf_alert else [])
        + stock_alerts
        + alerts.dac7_alerts(channels)
    )

    return DashboardOut(
        today=today,
        income_tax_included=settings.income_tax_withholding_enabled,
        net_month=this_month.net if this_month else 0,
        net_year=sales_net - sum(amount for _, amount in general),
        sales_count_year=len(year_sales),
        average_net_per_sale=margin.round_div(sales_net, len(year_sales)) if year_sales else None,
        average_days_to_sell=margin.round_div(sum(days), len(days)) if days else None,
        stock_value=sum(cost(item) for item in in_stock),
        stock_count=len(in_stock),
        projection_listed=ProjectionOut.model_validate(at_listed),
        projection_target=ProjectionOut.model_validate(at_target),
        items_by_status=by_status,
        thresholds=thresholds_out,
        urssaf=UrssafReminderOut(
            frequency=reminder.frequency,
            period_start=reminder.period.start,
            period_end=reminder.period.end,
            due_date=reminder.period.due,
            period_complete=reminder.period_complete,
            days_left=reminder.days_left,
            goods_revenue=reminder.goods_revenue,
            services_revenue=reminder.services_revenue,
            estimated_goods_contributions=reminder.estimated_goods_contributions,
            estimated_services_contributions=reminder.estimated_services_contributions,
        ),
        alerts=[AlertOut.model_validate(alert) for alert in all_alerts],
    )
