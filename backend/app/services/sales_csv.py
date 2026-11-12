"""Export CSV des ventes, lisible directement dans Excel ou Numbers en français."""

import csv
import io

from app.schemas.sales import SaleOut

HEADERS = [
    "Date de vente",
    "N° registre",
    "Pièce",
    "Canal",
    "Prix de vente",
    "Port facturé",
    "CA encaissé",
    "Cotisations sociales",
    "Impôt (versement libératoire)",
    "Formation",
    "Total prélèvements",
    "Prix d'achat",
    "Frais de la pièce",
    "Coût de revient",
    "Commission plateforme",
    "Port payé",
    "Net",
    "Marge nette %",
    "Rendement %",
    "Jours en stock",
    "Paiement",
    "Acheteur",
]


def _euros(cents: int) -> str:
    sign = "-" if cents < 0 else ""
    whole, rest = divmod(abs(cents), 100)
    return f"{sign}{whole},{rest:02d}"


def _percent(basis_points: int | None) -> str:
    if basis_points is None:
        return ""
    sign = "-" if basis_points < 0 else ""
    whole, rest = divmod(abs(basis_points), 100)
    return f"{sign}{whole},{rest:02d}"


def sales_to_csv(sales: list[SaleOut]) -> str:
    """Séparateur point-virgule, virgule décimale, et marque d'encodage pour les accents."""
    buffer = io.StringIO()
    writer = csv.writer(buffer, delimiter=";", lineterminator="\r\n")
    writer.writerow(HEADERS)
    for sale in sales:
        writer.writerow(
            [
                sale.sale_date.strftime("%d/%m/%Y"),
                sale.item_register_number,
                sale.item_title,
                sale.channel,
                _euros(sale.sale_price),
                _euros(sale.shipping_charged),
                _euros(sale.revenue),
                _euros(sale.levies.social),
                _euros(sale.levies.income_tax),
                _euros(sale.levies.training),
                _euros(sale.levies.total),
                _euros(sale.purchase_price),
                _euros(sale.expenses_total),
                _euros(sale.cost_price),
                _euros(sale.platform_fees),
                _euros(sale.shipping_cost),
                _euros(sale.net),
                _percent(sale.net_margin_bp),
                _percent(sale.yield_bp),
                "" if sale.days_in_stock is None else sale.days_in_stock,
                sale.payment_method or "",
                sale.buyer_name or "",
            ]
        )
    return "﻿" + buffer.getvalue()
