"""Calcul du net d'une vente et simulateur avant achat.

Fonctions pures : aucune lecture en base. Montants en centimes (entiers), taux en points de base
(1 pb = 0,01 %). Les cotisations portent sur le chiffre d'affaires encaissé (prix de l'objet +
port facturé à l'acheteur), jamais sur la marge.
"""

from dataclasses import dataclass
from datetime import date

from app.models.settings import Settings

BP_DIVISOR = 10_000  # 100 % en points de base


@dataclass(frozen=True)
class Rates:
    """Taux appliqués à une vente. Ils sont figés sur la vente à l'enregistrement."""

    social_bp: int
    income_tax_bp: int
    training_bp: int

    @property
    def total_bp(self) -> int:
        return self.social_bp + self.income_tax_bp + self.training_bp


@dataclass(frozen=True)
class Levies:
    """Prélèvements sur une vente, en centimes."""

    social: int
    income_tax: int
    training: int

    @property
    def total(self) -> int:
        return self.social + self.income_tax + self.training


@dataclass(frozen=True)
class SaleMargin:
    revenue: int  # assiette des cotisations et CA déclaré
    levies: Levies
    cost_price: int  # coût de revient : achat + frais de la pièce
    net: int
    net_margin_bp: int | None  # net / chiffre d'affaires
    yield_bp: int | None  # net / coût de revient
    days_in_stock: int | None


@dataclass(frozen=True)
class PurchaseSimulation:
    margin: SaleMargin
    min_net_target: int
    # Prix d'achat le plus haut qui laisse au moins `min_net_target` de net.
    # None si l'objectif est hors d'atteinte même avec un achat gratuit.
    max_purchase_price: int | None


def round_div(numerator: int, denominator: int) -> int:
    """Division entière arrondie au plus proche, la demie s'éloignant de zéro."""
    quotient, remainder = divmod(abs(numerator), denominator)
    if 2 * remainder >= denominator:
        quotient += 1
    return quotient if numerator >= 0 else -quotient


def ratio_bp(numerator: int, denominator: int) -> int | None:
    if denominator <= 0:
        return None
    return round_div(numerator * BP_DIVISOR, denominator)


def goods_rates(settings: Settings, on: date) -> Rates:
    """Taux « vente de marchandises » en vigueur à la date `on`.

    Le taux ACRE remplace le taux normal jusqu'à `acre_end_date` inclus. Sans versement
    libératoire, l'impôt sur le revenu ne fait pas partie des prélèvements (taux 0).
    """
    acre_applies = (
        settings.acre_end_date is not None
        and settings.acre_rate_social_goods_bp is not None
        and on <= settings.acre_end_date
    )
    return Rates(
        social_bp=(
            settings.acre_rate_social_goods_bp if acre_applies else settings.rate_social_goods_bp
        ),
        income_tax_bp=(
            settings.rate_income_tax_goods_bp if settings.income_tax_withholding_enabled else 0
        ),
        training_bp=settings.rate_training_goods_bp,
    )


def cost_price(purchase_price: int, expenses_total: int) -> int:
    """Coût de revient : prix d'achat + frais rattachés à la pièce."""
    return purchase_price + expenses_total


def days_in_stock(purchase_date: date, until: date) -> int:
    """Jours écoulés depuis l'achat, jusqu'à la vente ou jusqu'à aujourd'hui."""
    return (until - purchase_date).days


def compute_levies(revenue: int, rates: Rates) -> Levies:
    """Chaque prélèvement est arrondi au centime, puis additionné."""
    return Levies(
        social=round_div(revenue * rates.social_bp, BP_DIVISOR),
        income_tax=round_div(revenue * rates.income_tax_bp, BP_DIVISOR),
        training=round_div(revenue * rates.training_bp, BP_DIVISOR),
    )


def compute_sale_margin(
    *,
    sale_price: int,
    purchase_price: int,
    rates: Rates,
    expenses_total: int = 0,
    shipping_charged: int = 0,
    platform_fees: int = 0,
    shipping_cost: int = 0,
    purchase_date: date | None = None,
    sale_date: date | None = None,
) -> SaleMargin:
    """Net d'une vente.

    `expenses_total` : somme des frais rattachés à la pièce (les frais généraux n'entrent pas ici).
    `shipping_charged` : port facturé à l'acheteur ; `shipping_cost` : port payé au transporteur.
    """
    revenue = sale_price + shipping_charged
    levies = compute_levies(revenue, rates)
    cost = cost_price(purchase_price, expenses_total)
    net = revenue - levies.total - cost - platform_fees - shipping_cost
    return SaleMargin(
        revenue=revenue,
        levies=levies,
        cost_price=cost,
        net=net,
        net_margin_bp=ratio_bp(net, revenue),
        yield_bp=ratio_bp(net, cost),
        days_in_stock=(
            days_in_stock(purchase_date, sale_date)
            if purchase_date is not None and sale_date is not None
            else None
        ),
    )


def simulate_purchase(
    *,
    purchase_price: int,
    resale_price: int,
    rates: Rates,
    min_net_target: int,
    estimated_expenses: int = 0,
    shipping_charged: int = 0,
    platform_fees: int = 0,
    shipping_cost: int = 0,
) -> PurchaseSimulation:
    """Simulateur avant achat : net attendu et prix d'achat maximum pour tenir l'objectif."""
    margin = compute_sale_margin(
        sale_price=resale_price,
        purchase_price=purchase_price,
        rates=rates,
        expenses_total=estimated_expenses,
        shipping_charged=shipping_charged,
        platform_fees=platform_fees,
        shipping_cost=shipping_cost,
    )
    # Les prélèvements ne dépendent pas du prix d'achat : chaque centime payé en moins à l'achat
    # est un centime de net en plus.
    max_purchase_price = purchase_price + margin.net - min_net_target
    return PurchaseSimulation(
        margin=margin,
        min_net_target=min_net_target,
        max_purchase_price=max_purchase_price if max_purchase_price >= 0 else None,
    )


def break_even_price(
    cost: int, rates: Rates, *, platform_fees: int = 0, shipping_cost: int = 0
) -> int | None:
    """Prix point mort : le plus petit prix de vente qui laisse un net d'au moins zéro.

    `cost` est le coût de revient. None si les taux atteignent 100 % (aucun prix ne suffit).
    """
    if rates.total_bp >= BP_DIVISOR:
        return None

    def net(price: int) -> int:
        return price - compute_levies(price, rates).total - cost - platform_fees - shipping_cost

    charges = cost + platform_fees + shipping_cost
    price = -(-charges * BP_DIVISOR // (BP_DIVISOR - rates.total_bp))  # division arrondie au-dessus
    # Les arrondis au centime des prélèvements peuvent décaler le résultat d'un centime ou deux.
    while net(price) < 0:
        price += 1
    while price > 0 and net(price - 1) >= 0:
        price -= 1
    return price
