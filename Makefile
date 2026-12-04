SHELL := /bin/bash
VENV := backend/.venv/bin
API_PORT := $(or $(shell grep -E '^API_PORT=' .env 2>/dev/null | cut -d= -f2),8001)

.PHONY: install dev db migrate migration test lint dev-backend dev-frontend import \
	prod prod-logs backup import-prod deploy backup-pull app demo

## Installe tout : .env, venv Python, dépendances back et front.
install: .env
	python3 -m venv backend/.venv
	$(VENV)/python -m pip install --quiet --upgrade pip
	$(VENV)/python -m pip install --quiet -r backend/requirements-dev.txt
	cd frontend && npm install
	@echo ""
	@echo "Installation terminée. Renseigne ADMIN_EMAIL et ADMIN_PASSWORD dans .env, puis lance : make dev"

.env:
	cp .env.example .env
	perl -pi -e "s/^JWT_SECRET=.*/JWT_SECRET=$$(openssl rand -hex 32)/" .env

## Démarre PostgreSQL, applique les migrations, lance l'API et le front.
dev: db migrate
	$(MAKE) -j2 dev-backend dev-frontend

db:
	docker compose up -d --wait db

migrate:
	cd backend && .venv/bin/alembic upgrade head

## Génère une migration : make migration m="ajout de la table items"
migration:
	cd backend && .venv/bin/alembic revision --autogenerate -m "$(m)"

dev-backend:
	cd backend && .venv/bin/uvicorn app.main:app --reload --port $(API_PORT)

dev-frontend:
	cd frontend && npm run dev

test: db
	cd backend && .venv/bin/pytest

lint:
	cd backend && .venv/bin/ruff check . && .venv/bin/ruff format --check .
	cd frontend && npm run lint && npx tsc -b

## Construit et installe l'application Mac « CRM Rive » (double-clic pour tout démarrer).
app:
	bash desktop/build_app.sh

## Démonstration : base séparée remplie de données fictives, servie sur http://localhost:5190
## (connexion demo@example.com / demo-password). La base de travail n'est jamais touchée.
DEMO_ENV := DATABASE_URL=$(shell grep -E '^DATABASE_URL=' .env 2>/dev/null | cut -d= -f2- | sed -E 's,/[^/]+$$,/crm_rive_demo,') \
	ADMIN_EMAIL=demo@example.com ADMIN_PASSWORD=demo-password
demo: db
	docker compose exec -T db sh -c 'createdb -U "$$POSTGRES_USER" crm_rive_demo 2>/dev/null || true'
	cd backend && $(DEMO_ENV) .venv/bin/alembic upgrade head
	cd backend && $(DEMO_ENV) .venv/bin/python -m app.scripts.seed_demo
	cd frontend && npm run build
	$(DEMO_ENV) backend/.venv/bin/uvicorn server:app --app-dir desktop --port 5190

## Import du stock : make import f=import/stock_initial.csv (ajouter appliquer=1 pour écrire)
import: db migrate
	cd backend && .venv/bin/python -m app.scripts.import_stock "$(abspath $(f))" $(if $(appliquer),--appliquer,)

# ---------------------------------------------------------------------------
# Production (voir docs/deployment.md)
# ---------------------------------------------------------------------------
PROD := docker compose -f docker-compose.prod.yml

## Sur le serveur : construit et démarre (ou met à jour) l'outil.
prod:
	$(PROD) up -d --build

## Sur le serveur : affiche les journaux en direct.
prod-logs:
	$(PROD) logs -f --tail=100

## Sur le serveur : fait une sauvegarde tout de suite.
backup:
	$(PROD) exec backup /bin/bash /backup.sh une-fois

## Sur le serveur : make import-prod f=stock_initial.csv (ajouter appliquer=1 pour écrire)
import-prod:
	$(PROD) cp "$(f)" api:/tmp/stock.csv
	$(PROD) exec api python -m app.scripts.import_stock /tmp/stock.csv $(if $(appliquer),--appliquer,)

## Depuis ton ordinateur : make deploy h=ubuntu@adresse-du-serveur
## Envoie le code (jamais le .env, les photos ni les sauvegardes) puis relance l'outil.
deploy:
	@test -n "$(h)" || (echo "Indique le serveur : make deploy h=ubuntu@adresse" && exit 1)
	rsync -az --exclude .git --exclude .env --exclude .env.production --exclude node_modules \
		--exclude .venv --exclude __pycache__ --exclude frontend/dist --exclude uploads \
		--exclude backups --exclude sauvegardes --include import/modele_stock.csv \
		--exclude 'import/*.csv' ./ $(h):crm-rive/
	ssh $(h) 'cd crm-rive && docker compose -f docker-compose.prod.yml up -d --build'

## Depuis ton ordinateur : make backup-pull h=ubuntu@adresse-du-serveur
## Rapatrie les sauvegardes (base et photos) dans le dossier sauvegardes/.
backup-pull:
	@test -n "$(h)" || (echo "Indique le serveur : make backup-pull h=ubuntu@adresse" && exit 1)
	mkdir -p sauvegardes
	rsync -az $(h):crm-rive/backups/ sauvegardes/
