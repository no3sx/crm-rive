from datetime import date

import pytest
from sqlalchemy.orm import Session

from app.models import User
from app.services.items import list_items
from app.services.stock_import import parse_amount, parse_date, plan_import
from app.services.stock_import_apply import apply_plan

HEADER = (
    "lot;prix_lot;titre;categorie;marque;modele;etat;statut;prix_achat;date_achat;canal;"
    "paiement;vendeur;telephone;adresse_achat;emplacement;prix_affiche;notes"
)


def csv(*rows: str) -> str:
    return "﻿" + "\r\n".join((HEADER, *rows)) + "\r\n"


MARSALA = ";;Togo 1 place Marsala;Mobilier;Ligne Roset;Togo;Bon;En vente;1 400;02/11/2026;Leboncoin;Espèces;M. Durand;06 12 34 56 78;12 rue des Lilas, Rouen;Cellier;2 400;"  # noqa: E501
LOT = [
    "Lot gris;3 000;Togo 3 places gris;Mobilier;Ligne Roset;Togo;À nettoyer;;;03/11/2026;;;Mme Petit;;3 quai de Paris;;;",  # noqa: E501
    "Lot gris;3 000;Togo 1 place gris;mobilier;;;;;;03/11/2026;;;;;;;;",
    "Lot gris;3 000;Pouf bleu marine;;;;;;;03/11/2026;;;;;;;;",
]


@pytest.mark.parametrize(
    ("text", "expected"),
    [("1 400", 1_400_00), ("1400,5", 1_400_50), ("90 €", 90_00), ("0,99", 99), ("", None)],
)
def test_parse_amount(text: str, expected: int | None) -> None:
    assert parse_amount(text) == expected


def test_parse_date() -> None:
    assert parse_date("02/11/2026") == date(2026, 11, 2)
    assert parse_date("2026-11-02") == date(2026, 11, 2)
    with pytest.raises(ValueError):
        parse_date("2 novembre")


def test_plan_reads_items_and_lots() -> None:
    plan = plan_import(csv(MARSALA, "", *LOT))

    assert plan.errors == []
    assert plan.piece_count == 4
    item = plan.items[0]
    assert (item.title, item.purchase_price, item.purchase_date) == (
        "Togo 1 place Marsala",
        1_400_00,
        date(2026, 11, 2),
    )
    assert (item.condition.value, item.status.value, item.listed_price) == (
        "bon",
        "en_vente",
        2_400_00,
    )
    assert (item.seller_phone, item.location) == ("06 12 34 56 78", "Cellier")
    lot = plan.lots[0]
    assert (lot.label, lot.total_price, lot.seller_name) == ("Lot gris", 3_000_00, "Mme Petit")
    assert [piece.title for piece in lot.items] == [
        "Togo 3 places gris",
        "Togo 1 place gris",
        "Pouf bleu marine",
    ]
    assert lot.items[0].condition.value == "a_nettoyer"


def test_lot_price_can_come_from_piece_prices() -> None:
    rows = [
        "Chaises;;Chaise Eames 1;;;;;;90;01/10/2026;;;;;;;;",
        "Chaises;;Chaise Eames 2;;;;;;100;01/10/2026;;;;;;;;",
    ]
    lot = plan_import(csv(*rows)).lots[0]

    assert lot.total_price == 190_00
    assert [piece.purchase_price for piece in lot.items] == [90_00, 100_00]


def test_errors_are_reported_line_by_line() -> None:
    plan = plan_import(
        csv(
            ";;Sans prix;;;;;;;02/11/2026;;;;;;;;",
            ";;Sans date;;;;;;100;;;;;;;;;",
            ";;Mauvais état;;;;abîmé;;100;02/11/2026;;;;;;;;",
            ";;Prix illisible;;;;;;mille;02/11/2026;;;;;;;;",
            ";;Vendue;;;;;vendu;100;02/11/2026;;;;;;;;",
            "Seul;100;Lot d'une pièce;;;;;;;02/11/2026;;;;;;;;",
            "Faux;100;A;;;;;;30;02/11/2026;;;;;;;;",
            "Faux;100;B;;;;;;30;02/11/2026;;;;;;;;",
        )
    )

    assert len(plan.errors) == 7
    assert plan.errors[0] == "Ligne 2 : prix_achat manquant."
    assert plan.errors[1] == "Ligne 3 : date_achat manquante."
    assert plan.errors[2] == "Ligne 4 : état inconnu « abîmé »."
    assert plan.errors[3] == "Ligne 5 : montant illisible « mille »."
    assert plan.errors[4].startswith("Ligne 6 : une pièce déjà vendue")
    assert plan.errors[5].startswith("Lot « Seul » (ligne 7) : un lot contient au moins deux")
    assert "la somme des prix des pièces (60 €)" in plan.errors[6]


def test_missing_columns() -> None:
    assert plan_import("titre;prix\nA;1\n").errors == ["Colonnes manquantes : prix_achat, lot."]


def test_apply_creates_items_and_lots_once(db: Session, user: User) -> None:
    plan = plan_import(csv(MARSALA, *LOT))

    first = apply_plan(db, user.id, plan)
    again = apply_plan(db, user.id, plan)

    assert len(first.created) == 2 and first.skipped == []
    assert again.created == [] and len(again.skipped) == 2
    items = list_items(db, user.id)
    assert sorted(item.register_number for item in items) == [1, 2, 3, 4]
    marsala = next(item for item in items if item.title == "Togo 1 place Marsala")
    assert (marsala.status.value, marsala.listed_at) == ("en_vente", date(2026, 11, 2))
    assert sorted(item.purchase_price for item in items if item.lot_id) == [1_000_00] * 3


def test_apply_refuses_a_plan_with_errors(db: Session, user: User) -> None:
    with pytest.raises(ValueError):
        apply_plan(db, user.id, plan_import(csv(";;Sans prix;;;;;;;02/11/2026;;;;;;;;")))


def test_identical_pieces_are_all_imported_once(db: Session, user: User) -> None:
    chair = ";;Chaise Eames;;Vitra;;;;90;15/10/2026;;;;;;;;"
    two = plan_import(csv(chair, chair))
    three = plan_import(csv(chair, chair, chair))

    assert len(apply_plan(db, user.id, two).created) == 2
    rerun = apply_plan(db, user.id, three)  # une chaise de plus ajoutée au fichier

    assert (len(rerun.created), len(rerun.skipped)) == (1, 2)
    assert len(list_items(db, user.id)) == 3
