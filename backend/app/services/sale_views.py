"""Mise en forme des ventes pour l'API : chaque vente avec son net, et les totaux par mois."""

from datetime import date

from sqlalchemy.orm import Session

from app.models import Sale
from app.models.enums import PhotoKind
from app.schemas.sales import LeviesOut, MonthTotalsOut, SaleOut, SalesListOut
from app.services import margin
from app.services.expenses import list_expenses
from app.services.sales_summary import monthly_totals
from app.services.storage import public_url


def sale_rates(sale: Sale) -> margin.Rates:
    """Taux figés sur la vente à son enregistrement."""
    return margin.Rates(
        social_bp=sale.rate_social_bp,
        income_tax_bp=sale.rate_income_tax_bp,
        training_bp=sale.rate_training_bp,
    )


def sale_margin(sale: Sale) -> margin.SaleMargin:
    item = sale.item
    return margin.compute_sale_margin(
        sale_price=sale.sale_price,
        shipping_charged=sale.shipping_charged,
        platform_fees=sale.platform_fees,
        shipping_cost=sale.shipping_cost,
        purchase_price=item.purchase_price,
        expenses_total=sum(expense.amount for expense in item.expenses),
        rates=sale_rates(sale),
        purchase_date=item.purchase_date,
        sale_date=sale.sale_date,
    )


def sale_out(sale: Sale) -> SaleOut:
    item = sale.item
    computed = sale_margin(sale)
    cover = next((photo for photo in item.photos if photo.kind is PhotoKind.PIECE), None)
    return SaleOut(
        **{column.key: getattr(sale, column.key) for column in Sale.__table__.columns},
        item_title=item.title,
        item_register_number=item.register_number,
        item_cover_photo_url=public_url(cover.path) if cover else None,
        purchase_date=item.purchase_date,
        purchase_price=item.purchase_price,
        expenses_total=computed.cost_price - item.purchase_price,
        revenue=computed.revenue,
        levies=LeviesOut(
            social=computed.levies.social,
            income_tax=computed.levies.income_tax,
            training=computed.levies.training,
            total=computed.levies.total,
        ),
        cost_price=computed.cost_price,
        net=computed.net,
        net_margin_bp=computed.net_margin_bp,
        yield_bp=computed.yield_bp,
        days_in_stock=computed.days_in_stock,
        income_tax_included=sale.rate_income_tax_bp > 0,
    )


def sales_list_out(
    db: Session,
    user_id: int,
    sales: list[Sale],
    *,
    date_from: date | None,
    date_to: date | None,
    with_general_expenses: bool,
) -> SalesListOut:
    """Ventes et totaux mensuels. Les frais généraux ne sont comptés que sans filtre de canal :
    ils ne se rattachent à aucun canal en particulier."""
    general = []
    if with_general_expenses:
        general = [
            (expense.date, expense.amount)
            for expense in list_expenses(db, user_id, general=True)
            if (date_from is None or expense.date >= date_from)
            and (date_to is None or expense.date <= date_to)
        ]
    months = monthly_totals(((sale.sale_date, sale_margin(sale)) for sale in sales), general)
    return SalesListOut(
        sales=[sale_out(sale) for sale in sales],
        months=[
            MonthTotalsOut(
                month=totals.month,
                sales_count=totals.sales_count,
                revenue=totals.revenue,
                levies=totals.levies,
                sales_net=totals.sales_net,
                general_expenses=totals.general_expenses,
                net=totals.net,
            )
            for totals in months
        ],
    )
