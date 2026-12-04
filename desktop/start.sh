#!/bin/bash
# Démarre l'outil pour l'application Mac : Docker, base, migrations, interface, serveur.
#
# Lancé par « CRM Rive.app », qui lit les lignes « ÉTAPE … » pour afficher l'avancement. Le
# serveur remplace ce script (exec) : l'application l'arrête en se fermant.
set -euo pipefail
cd "$(dirname "$0")/.."

# Une application lancée depuis le Finder n'hérite pas du PATH du terminal.
export PATH="$HOME/.docker/bin:/usr/local/bin:/opt/homebrew/bin:/Applications/Docker.app/Contents/Resources/bin:$PATH"
PORT="${DESKTOP_PORT:-5180}"

step() { echo "ÉTAPE $*"; }

if ! docker info >/dev/null 2>&1; then
  step "Démarrage de Docker…"
  open -g -a Docker
  for _ in $(seq 1 90); do
    docker info >/dev/null 2>&1 && break
    sleep 2
  done
  docker info >/dev/null 2>&1 || { echo "Docker ne répond pas après 3 minutes."; exit 1; }
fi

step "Démarrage de la base de données…"
docker compose up -d --wait db

step "Mise à jour de la base…"
(cd backend && .venv/bin/alembic upgrade head)

# Interface recompilée seulement si le code a changé depuis la dernière fois.
if [ ! -f frontend/dist/index.html ] ||
  [ -n "$(find frontend/src frontend/public frontend/index.html -newer frontend/dist/index.html -print -quit)" ]; then
  step "Préparation de l'interface…"
  (cd frontend && npm run build)
fi

step "Ouverture…"
exec backend/.venv/bin/uvicorn server:app --app-dir desktop --host 0.0.0.0 --port "$PORT"
