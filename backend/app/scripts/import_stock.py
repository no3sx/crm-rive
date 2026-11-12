"""Import initial du stock : `make import f=chemin/du/fichier.csv [appliquer=1]`.

Sans `appliquer=1`, le fichier est seulement vérifié : rien n'est écrit en base.
Les pièces sont rattachées au compte de ADMIN_EMAIL (.env).
"""

import argparse
import sys
from pathlib import Path

from app.core.config import get_config
from app.core.db import SessionLocal
from app.services.accounts import get_user_by_email
from app.services.formatting import euros
from app.services.stock_import import plan_import
from app.services.stock_import_apply import apply_plan


def main() -> int:
    parser = argparse.ArgumentParser(description="Import initial du stock depuis un CSV.")
    parser.add_argument("fichier", type=Path)
    parser.add_argument("--appliquer", action="store_true", help="écrire en base")
    args = parser.parse_args()

    if not args.fichier.is_file():
        print(f"Fichier introuvable : {args.fichier}")
        return 1
    plan = plan_import(args.fichier.read_text(encoding="utf-8-sig"))

    for item in plan.items:
        print(
            f"  Pièce  {item.title} — {euros(item.purchase_price)} — {item.purchase_date:%d/%m/%Y}"
        )
    for lot in plan.lots:
        print(f"  Lot    {lot.label} — {euros(lot.total_price)} — {len(lot.items)} pièces")
        for piece in lot.items:
            share = "part égale" if piece.purchase_price is None else euros(piece.purchase_price)
            print(f"           · {piece.title} ({share})")
    if plan.errors:
        print(f"\n{len(plan.errors)} erreur(s) à corriger dans le fichier :")
        for error in plan.errors:
            print(f"  ✗ {error}")
        return 1
    print(f"\n{plan.piece_count} pièce(s) prête(s) à importer.")
    if not args.appliquer:
        print("Vérification seulement. Pour écrire en base : ajoute appliquer=1.")
        return 0

    email = get_config().admin_email
    with SessionLocal() as db:
        user = get_user_by_email(db, email) if email else None
        if user is None:
            print(
                "Compte introuvable : renseigne ADMIN_EMAIL dans .env et lance make dev une fois."
            )
            return 1
        report = apply_plan(db, user.id, plan)
    for line in report.created:
        print(f"  ✓ {line}")
    for line in report.skipped:
        print(f"  = déjà présent, ignoré : {line}")
    print(f"\nImport terminé : {len(report.created)} créé(s), {len(report.skipped)} ignoré(s).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
