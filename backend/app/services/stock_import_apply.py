"""Écriture en base d'un import préparé par `stock_import.plan_import`.

Passe par les mêmes services que l'interface : numéros de registre, répartition des lots et
contrôles sont identiques. Relancer l'import ne crée pas de doublon.
"""

from dataclasses import dataclass, field

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Item, Lot
from app.services.items import create_item
from app.services.lots import create_lot
from app.services.stock_import import ImportPlan


@dataclass
class ImportReport:
    created: list[str] = field(default_factory=list)
    skipped: list[str] = field(default_factory=list)


def _existing_count(db: Session, user_id: int, title: str, purchase_date, price: int) -> int:
    """Pièces seules (hors lot) déjà en base avec ce nom, cette date et ce prix."""
    return len(
        db.scalars(
            select(Item.id).where(
                Item.user_id == user_id,
                Item.lot_id.is_(None),
                Item.title == title,
                Item.purchase_date == purchase_date,
                Item.purchase_price == price,
                Item.cancelled_at.is_(None),
            )
        ).all()
    )


def _lot_exists(db: Session, user_id: int, label: str | None, purchase_date) -> bool:
    return (
        db.scalar(
            select(Lot.id).where(
                Lot.user_id == user_id, Lot.label == label, Lot.purchase_date == purchase_date
            )
        )
        is not None
    )


def apply_plan(db: Session, user_id: int, plan: ImportPlan) -> ImportReport:
    """Crée les pièces et les lots dans l'ordre du fichier (lots après les pièces seules)."""
    if plan.errors:
        raise ValueError("L'import contient des erreurs : corrige le fichier d'abord.")
    report = ImportReport()
    # Six chaises identiques sont six pièces : on compte les exemplaires déjà présents, ligne par
    # ligne, au lieu de considérer la deuxième comme un doublon de la première.
    already: dict[tuple, int] = {}
    for data in plan.items:
        label = f"{data.title} ({data.purchase_date:%d/%m/%Y})"
        key = (data.title, data.purchase_date, data.purchase_price)
        if key not in already:
            already[key] = _existing_count(db, user_id, *key)
        if already[key] > 0:
            already[key] -= 1
            report.skipped.append(label)
            continue
        item = create_item(db, user_id, data, today=data.listed_at or data.purchase_date)
        report.created.append(f"n° {item.register_number} {label}")
    for data in plan.lots:
        label = f"lot « {data.label} » ({data.purchase_date:%d/%m/%Y})"
        if _lot_exists(db, user_id, data.label, data.purchase_date):
            report.skipped.append(label)
            continue
        lot = create_lot(db, user_id, data)
        numbers = ", ".join(str(item.register_number) for item in lot.items)
        report.created.append(f"n° {numbers} {label}")
    return report
