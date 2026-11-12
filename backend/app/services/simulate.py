"""Simulateur : net d'une vente envisagée, avant achat ou pour une pièce en stock."""

from datetime import date

from sqlalchemy.orm import Session

from app.schemas.price_references import ModelStatsOut
from app.schemas.sales import LeviesOut
from app.schemas.simulate import SimulateIn, SimulateOut
from app.services import margin
from app.services.items import get_item
from app.services.price_references import stats_for
from app.services.settings import ensure_settings


def simulate(db: Session, user_id: int, data: SimulateIn, today: date | None = None) -> SimulateOut:
    settings = ensure_settings(db, user_id)
    brand, model = data.brand, data.model
    if data.item_id is not None:
        item = get_item(db, user_id, data.item_id)
        purchase_price = item.purchase_price
        expenses = sum(expense.amount for expense in item.expenses)
        brand, model = brand or item.brand, model or item.model
    else:
        purchase_price = data.purchase_price or 0
        expenses = data.estimated_expenses

    rates = margin.goods_rates(settings, data.sale_date or today or date.today())
    result = margin.simulate_purchase(
        purchase_price=purchase_price,
        estimated_expenses=expenses,
        resale_price=data.resale_price,
        shipping_charged=data.shipping_charged,
        platform_fees=data.platform_fees,
        shipping_cost=data.shipping_cost,
        rates=rates,
        min_net_target=settings.min_net_target,
    )
    computed = result.margin
    reference = stats_for(db, user_id, brand, model) if brand and model else None
    return SimulateOut(
        purchase_price=purchase_price,
        expenses_total=expenses,
        revenue=computed.revenue,
        levies=LeviesOut(
            social=computed.levies.social,
            income_tax=computed.levies.income_tax,
            training=computed.levies.training,
            total=computed.levies.total,
        ),
        rate_social_bp=rates.social_bp,
        rate_income_tax_bp=rates.income_tax_bp,
        rate_training_bp=rates.training_bp,
        income_tax_included=settings.income_tax_withholding_enabled,
        cost_price=computed.cost_price,
        platform_fees=data.platform_fees,
        shipping_cost=data.shipping_cost,
        net=computed.net,
        net_margin_bp=computed.net_margin_bp,
        yield_bp=computed.yield_bp,
        min_net_target=result.min_net_target,
        max_purchase_price=result.max_purchase_price,
        break_even_price=margin.break_even_price(
            computed.cost_price,
            rates,
            platform_fees=data.platform_fees,
            shipping_cost=data.shipping_cost,
        ),
        reference=ModelStatsOut.model_validate(reference) if reference else None,
    )
