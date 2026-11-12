"""Vente prévisionnelle du stock : ce que rapporterait le stock vendu au prix affiché ou au prix
cible. Fonctions pures.

Estimation : taux du jour, sans commission ni port (inconnus avant la vente).
"""

from dataclasses import dataclass

from app.services import margin


@dataclass(frozen=True)
class StockPiece:
    purchase_price: int
    expenses_total: int
    listed_price: int | None
    target_price: int | None


@dataclass(frozen=True)
class Projection:
    count: int  # pièces qui ont ce prix
    missing: int  # pièces en stock sans ce prix (non comptées)
    revenue: int
    cost_price: int  # coût de revient des pièces comptées
    net: int


def _project(pieces: list[StockPiece], prices: list[int | None], rates: margin.Rates) -> Projection:
    counted = [
        (piece, price) for piece, price in zip(pieces, prices, strict=True) if price is not None
    ]
    margins = [
        margin.compute_sale_margin(
            sale_price=price,
            purchase_price=piece.purchase_price,
            expenses_total=piece.expenses_total,
            rates=rates,
        )
        for piece, price in counted
    ]
    return Projection(
        count=len(counted),
        missing=len(pieces) - len(counted),
        revenue=sum(computed.revenue for computed in margins),
        cost_price=sum(computed.cost_price for computed in margins),
        net=sum(computed.net for computed in margins),
    )


def project_stock(pieces: list[StockPiece], rates: margin.Rates) -> tuple[Projection, Projection]:
    """(au prix affiché, au prix cible). Chaque total ne compte que les pièces qui ont ce prix."""
    return (
        _project(pieces, [piece.listed_price for piece in pieces], rates),
        _project(pieces, [piece.target_price for piece in pieces], rates),
    )
