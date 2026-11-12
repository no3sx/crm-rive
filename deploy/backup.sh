#!/bin/bash
# Sauvegarde quotidienne : export de la base PostgreSQL et copie des photos.
#
# Tourne dans le service « backup » de docker-compose.prod.yml. La connexion à la base vient
# des variables PGHOST, PGUSER, PGPASSWORD et PGDATABASE.
#   /backups/base/    un export compressé par jour, gardé BACKUP_KEEP_DAYS jours
#   /backups/photos/  copie des photos (une photo supprimée dans l'outil y reste)
#
# Usage : backup.sh           boucle : une sauvegarde par jour à BACKUP_HOUR
#         backup.sh une-fois  une seule sauvegarde, tout de suite
set -euo pipefail

KEEP_DAYS="${BACKUP_KEEP_DAYS:-30}"
HOUR="${BACKUP_HOUR:-03:00}"
DIR=/backups

log() { echo "$(date '+%F %T') $*"; }

backup_once() {
  mkdir -p "$DIR/base" "$DIR/photos"
  local target="$DIR/base/crm_rive_$(date +%Y-%m-%d_%H%M).sql.gz"
  local partial="$target.partiel"

  # Écrit d'abord un fichier provisoire : un export interrompu ne passe jamais pour une sauvegarde.
  if pg_dump --no-owner --no-privileges | gzip > "$partial" && gzip -t "$partial"; then
    mv "$partial" "$target"
    log "base sauvegardée : $target ($(du -h "$target" | cut -f1))"
  else
    log "ÉCHEC de la sauvegarde de la base" >&2
    return 1
  fi

  if [ -d /uploads ]; then
    cp -a -u /uploads/. "$DIR/photos/"
    log "photos copiées : $(find "$DIR/photos" -type f | wc -l) fichier(s)"
  fi

  # Ménage seulement après une sauvegarde réussie : il reste toujours au moins la dernière.
  find "$DIR/base" -name 'crm_rive_*.sql.gz' -mtime "+$KEEP_DAYS" -print -delete |
    while read -r old; do log "ancienne sauvegarde supprimée : $old"; done
}

if [ "${1:-}" = "une-fois" ]; then
  backup_once
  exit 0
fi

# Au démarrage : une sauvegarde tout de suite s'il n'y en a aucune de moins de 20 heures.
if [ -z "$(find "$DIR/base" -name 'crm_rive_*.sql.gz' -mmin -1200 2>/dev/null | head -1)" ]; then
  backup_once || true
fi

while true; do
  now=$(date +%s)
  next=$(date -d "today $HOUR" +%s)
  if [ "$next" -le "$now" ]; then
    next=$(date -d "tomorrow $HOUR" +%s)
  fi
  log "prochaine sauvegarde : $(date -d "@$next" '+%F %T')"
  sleep $((next - now))
  backup_once || true
done
