SHELL := /bin/bash
VENV := backend/.venv/bin
API_PORT := $(or $(shell grep -E '^API_PORT=' .env 2>/dev/null | cut -d= -f2),8001)

.PHONY: install dev db migrate migration test lint dev-backend dev-frontend import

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

## Import du stock : make import f=import/stock_initial.csv (ajouter appliquer=1 pour écrire)
import: db migrate
	cd backend && .venv/bin/python -m app.scripts.import_stock "$(abspath $(f))" $(if $(appliquer),--appliquer,)
