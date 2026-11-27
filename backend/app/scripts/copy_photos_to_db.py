"""Copie les photos du disque vers la base (passage à un hébergement sans disque, Vercel).

    DATABASE_URL=<base cible> python -m app.scripts.copy_photos_to_db [dossier des photos]

Pour chaque photo connue de la base cible, le fichier est lu sur le disque (par défaut le
dossier UPLOAD_DIR) et enregistré en base. Relancer le script ne crée pas de doublon.
"""

import sys
from pathlib import Path

from sqlalchemy import select

from app.core.config import get_config
from app.core.db import SessionLocal
from app.models import ItemPhoto, StoredFile
from app.services.storage import LocalStorage


def main() -> int:
    folder = Path(sys.argv[1]) if len(sys.argv) > 1 else get_config().upload_dir
    disk = LocalStorage(folder)
    copied = missing = present = 0
    with SessionLocal() as db:
        for key in db.scalars(select(ItemPhoto.path)):
            if db.get(StoredFile, key) is not None:
                present += 1
                continue
            data = disk.read(key)
            if data is None:
                print(f"  ✗ introuvable sur le disque : {key}")
                missing += 1
                continue
            db.add(StoredFile(key=key, data=data))
            db.commit()
            copied += 1
    print(f"{copied} photo(s) copiée(s), {present} déjà en base, {missing} introuvable(s).")
    return 1 if missing else 0


if __name__ == "__main__":
    sys.exit(main())
