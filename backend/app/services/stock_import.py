"""Import initial du stock depuis un fichier CSV (point-virgule, comme Excel en français).

Lecture et vérification seulement : aucune écriture en base ici. Chaque ligne décrit une pièce ;
les lignes qui partagent la même valeur de « lot » forment un achat groupé.
"""

import csv
import io
import re
import unicodedata
from dataclasses import dataclass, field
from datetime import date, datetime

from pydantic import ValidationError

from app.models.enums import ItemCategory, ItemCondition, ItemStatus
from app.schemas.items import ItemCreate
from app.schemas.lots import LotCreate
from app.services.formatting import euros

COLUMNS = [
    "lot",
    "prix_lot",
    "titre",
    "categorie",
    "marque",
    "modele",
    "etat",
    "statut",
    "prix_achat",
    "date_achat",
    "canal",
    "paiement",
    "vendeur",
    "telephone",
    "adresse_achat",
    "emplacement",
    "prix_affiche",
    "notes",
]

_CATEGORIES = {
    "mobilier": ItemCategory.FURNITURE,
    "meuble": ItemCategory.FURNITURE,
    "cartes": ItemCategory.CARDS,
    "carte": ItemCategory.CARDS,
    "pokemon": ItemCategory.CARDS,
    "montre": ItemCategory.WATCH,
    "montres": ItemCategory.WATCH,
    "autre": ItemCategory.OTHER,
}


@dataclass
class ImportPlan:
    items: list[ItemCreate] = field(default_factory=list)
    lots: list[LotCreate] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)

    @property
    def piece_count(self) -> int:
        return len(self.items) + sum(len(lot.items) for lot in self.lots)


def _key(text: str) -> str:
    """« Très bon » → « tres_bon » : on accepte les libellés tels qu'on les écrit."""
    plain = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "_", plain.casefold()).strip("_")


def parse_amount(text: str) -> int | None:
    """« 1 400 », « 1400,50 », « 1 400 € » → centimes ; vide → None. Lève ValueError sinon."""
    cleaned = re.sub(r"[\s  €]", "", text).replace(",", ".")
    if not cleaned:
        return None
    if not re.fullmatch(r"\d+(\.\d{1,2})?", cleaned):
        raise ValueError(f"montant illisible « {text.strip()} »")
    whole, _, decimals = cleaned.partition(".")
    return int(whole) * 100 + int(decimals.ljust(2, "0") or 0)


def parse_date(text: str) -> date | None:
    value = text.strip()
    if not value:
        return None
    for pattern in ("%d/%m/%Y", "%Y-%m-%d", "%d/%m/%y"):
        try:
            return datetime.strptime(value, pattern).date()
        except ValueError:
            continue
    raise ValueError(f"date illisible « {value} » (attendu : 02/11/2026)")


def _enum(text: str, enum_type, aliases: dict | None = None, label: str = ""):
    if not text.strip():
        return None
    key = _key(text)
    if aliases and key in aliases:
        return aliases[key]
    try:
        return enum_type(key)
    except ValueError:
        raise ValueError(f"{label} inconnu « {text.strip()} »") from None


def _row_fields(row: dict[str, str]) -> dict[str, object]:
    """Champs communs d'une ligne, convertis. Lève ValueError avec un message lisible."""
    text = {name: (row.get(name) or "").strip() for name in COLUMNS}
    values: dict[str, object] = {
        "title": text["titre"],
        "category": _enum(text["categorie"], ItemCategory, _CATEGORIES, "catégorie")
        or ItemCategory.FURNITURE,
        "brand": text["marque"] or None,
        "model": text["modele"] or None,
        "condition": _enum(text["etat"], ItemCondition, label="état"),
        "location": text["emplacement"] or None,
        "notes": text["notes"] or None,
    }
    purchase_date = parse_date(text["date_achat"])
    if purchase_date is None:
        # Sans date, la pièce serait datée du jour de l'import : jours en stock et registre faux.
        raise ValueError("date_achat manquante")
    purchase = {
        "purchase_date": purchase_date,
        "purchase_channel": text["canal"] or None,
        "purchase_payment_method": text["paiement"] or None,
        "seller_name": text["vendeur"] or None,
        "seller_phone": text["telephone"] or None,
        "purchase_address": text["adresse_achat"] or None,
    }
    status = _enum(text["statut"], ItemStatus, label="statut")
    return {
        "piece": values,
        "purchase": purchase,
        "price": parse_amount(text["prix_achat"]),
        "lot_price": parse_amount(text["prix_lot"]),
        "status": status,
        "listed_price": parse_amount(text["prix_affiche"]),
        "lot": text["lot"],
    }


def _validation_message(error: ValidationError) -> str:
    first = error.errors()[0]
    where = ".".join(str(part) for part in first["loc"])
    return f"{where} : {first['msg'].removeprefix('Value error, ')}"


def plan_import(content: str) -> ImportPlan:
    """Lit le CSV et prépare les créations. Toutes les erreurs sont collectées, ligne par ligne."""
    plan = ImportPlan()
    reader = csv.DictReader(io.StringIO(content.lstrip("﻿")), delimiter=";")
    missing = [
        name for name in ("titre", "prix_achat", "lot") if name not in (reader.fieldnames or [])
    ]
    if missing:
        plan.errors.append(f"Colonnes manquantes : {', '.join(missing)}.")
        return plan

    lots: dict[str, list[tuple[int, dict]]] = {}
    for line, row in enumerate(reader, start=2):
        if not any((value or "").strip() for value in row.values()):
            continue  # ligne vide
        try:
            fields = _row_fields(row)
        except ValueError as error:
            plan.errors.append(f"Ligne {line} : {error}.")
            continue
        if fields["lot"]:
            lots.setdefault(fields["lot"], []).append((line, fields))
            continue
        if fields["price"] is None:
            plan.errors.append(f"Ligne {line} : prix_achat manquant.")
            continue
        if fields["status"] is ItemStatus.VENDU:
            plan.errors.append(
                f"Ligne {line} : une pièce déjà vendue s'importe « en vente », puis on enregistre "
                "sa vente dans l'application."
            )
            continue
        purchase = {name: value for name, value in fields["purchase"].items() if value is not None}
        try:
            plan.items.append(
                ItemCreate(
                    **fields["piece"],
                    **purchase,
                    purchase_price=fields["price"],
                    status=fields["status"] or ItemStatus.ACHETE,
                    listed_price=fields["listed_price"],
                )
            )
        except ValidationError as error:
            plan.errors.append(f"Ligne {line} : {_validation_message(error)}.")

    for name, rows in lots.items():
        lines = ", ".join(str(line) for line, _ in rows)
        if len(rows) < 2:
            plan.errors.append(
                f"Lot « {name} » (ligne {lines}) : un lot contient au moins deux pièces ; "
                "sinon laisse la colonne lot vide."
            )
            continue
        totals = {fields["lot_price"] for _, fields in rows} - {None}
        prices = [fields["price"] for _, fields in rows]
        if len(totals) > 1:
            plan.errors.append(f"Lot « {name} » (lignes {lines}) : prix_lot différents.")
            continue
        total = totals.pop() if totals else (sum(prices) if None not in prices else None)
        if total is None:
            plan.errors.append(
                f"Lot « {name} » (lignes {lines}) : indique prix_lot, ou le prix de chaque pièce."
            )
            continue
        if None not in prices and sum(prices) != total:
            plan.errors.append(
                f"Lot « {name} » (lignes {lines}) : la somme des prix des pièces "
                f"({euros(sum(prices))}) doit être égale au prix du lot ({euros(total)})."
            )
            continue
        first = rows[0][1]
        purchase = {key: value for key, value in first["purchase"].items() if value is not None}
        try:
            plan.lots.append(
                LotCreate(
                    label=name,
                    total_price=total,
                    **purchase,
                    items=[
                        {**fields["piece"], "purchase_price": fields["price"]} for _, fields in rows
                    ],
                )
            )
        except ValidationError as error:
            plan.errors.append(f"Lot « {name} » (lignes {lines}) : {_validation_message(error)}.")
        statuses = {fields["status"] for _, fields in rows} - {None, ItemStatus.ACHETE}
        if statuses:
            plan.errors.append(
                f"Lot « {name} » : le statut se change après l'import, pièce par pièce."
            )
    return plan
