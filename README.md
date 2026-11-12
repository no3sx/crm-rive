# CRM Rive

Outil de gestion pour une activité d'achat-revente (mobilier design, cartes Pokémon, montres) en micro-entreprise : stock, net après cotisations, seuils fiscaux, registre des objets d'occasion.

## Prérequis

Docker Desktop (démarré), Python 3.12 ou plus, Node 20 ou plus.

## Lancer le projet

```bash
make install        # 1. installe tout et crée le fichier .env
# 2. ouvre .env et renseigne ADMIN_EMAIL et ADMIN_PASSWORD
make dev            # 3. démarre la base, l'API et l'interface
```

Ouvre ensuite <http://localhost:5173> et connecte-toi avec l'e-mail et le mot de passe du `.env`.

Pour changer de mot de passe : modifie `ADMIN_PASSWORD` dans `.env` et relance `make dev`.

### Sur le téléphone

Le téléphone doit être sur le même Wi-Fi que l'ordinateur. `make dev` affiche une ligne `Network: http://192.168.x.x:5173/` : ouvre cette adresse sur le téléphone.

Les photos sont enregistrées dans le dossier `uploads/` à la racine du projet (jamais commité).

## Commandes utiles

| Commande | Effet |
| --- | --- |
| `make test` | Lance les tests du backend (pytest) |
| `make lint` | Vérifie le style et les types (back et front) |
| `make migrate` | Applique les migrations de la base |
| `make migration m="message"` | Génère une migration à partir des modèles |
| `docker compose down` | Arrête PostgreSQL (les données sont conservées) |

## Ports

| Service | Port par défaut | Variable dans `.env` |
| --- | --- | --- |
| Interface | 5173 | — |
| API | 8001 | `API_PORT` |
| PostgreSQL | 5433 | `POSTGRES_PORT` (et `DATABASE_URL`) |

La documentation interactive de l'API est sur <http://localhost:8001/docs>.

## Organisation

```
backend/app/     API FastAPI : core, models, schemas, routers, services, tests
backend/alembic/ migrations de la base
frontend/src/    interface React : api, components, features, pages, lib
```
