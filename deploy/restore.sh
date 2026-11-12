#!/bin/bash
# Restaure la base à partir d'une sauvegarde. REMPLACE toutes les données actuelles.
#
# Usage (sur le serveur, l'API arrêtée) :
#   docker compose -f docker-compose.prod.yml stop api
#   docker compose -f docker-compose.prod.yml run --rm --entrypoint /bin/bash backup \
#     /restore.sh /backups/base/crm_rive_2026-11-12_0300.sql.gz
#   docker compose -f docker-compose.prod.yml start api
set -euo pipefail

file="${1:-}"
if [ -z "$file" ] || [ ! -f "$file" ]; then
  echo "Fichier de sauvegarde introuvable : ${file:-(aucun)}"
  echo "Sauvegardes disponibles :"
  ls -1 /backups/base/ 2>/dev/null || true
  exit 1
fi
gzip -t "$file"

echo "La base « $PGDATABASE » va être entièrement remplacée par : $file"
if [ "${RESTORE_CONFIRM:-}" != "$PGDATABASE" ]; then
  read -r -p "Tape le nom de la base ($PGDATABASE) pour confirmer : " answer
  if [ "$answer" != "$PGDATABASE" ]; then
    echo "Restauration abandonnée."
    exit 1
  fi
fi

psql -v ON_ERROR_STOP=1 -q -c "DROP SCHEMA public CASCADE; CREATE SCHEMA public;"
gunzip -c "$file" | psql -v ON_ERROR_STOP=1 -q
echo "Restauration terminée. Redémarre l'API : docker compose -f docker-compose.prod.yml start api"
