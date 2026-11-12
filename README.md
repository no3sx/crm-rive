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

En développement, le téléphone doit être sur le même Wi-Fi que l'ordinateur. `make dev` affiche une ligne `Network: http://192.168.x.x:5173/` : ouvre cette adresse sur le téléphone.

Les photos sont enregistrées dans le dossier `uploads/` à la racine du projet (jamais commité).

## Importer le stock existant

1. Copie `import/modele_stock.csv` en `import/stock_initial.csv` et ouvre-le dans Excel ou Numbers (séparateur point-virgule).
2. Une ligne par pièce. Obligatoire : `titre`, `date_achat` (02/11/2026) et un prix. Pour une pièce seule, `prix_achat`. Pour un lot, donne le même nom dans la colonne `lot` à toutes ses pièces, et soit `prix_lot` (réparti à parts égales), soit le `prix_achat` de chaque pièce.
3. Vérifie sans rien écrire : `make import f=import/stock_initial.csv`
4. Quand il n'y a plus d'erreur, importe : `make import f=import/stock_initial.csv appliquer=1`

Relancer l'import ne crée pas de doublon. Les fichiers remplis dans `import/` ne sont pas commités (ils contiennent les coordonnées des vendeurs). Les photos s'ajoutent ensuite depuis la fiche de chaque pièce.

Valeurs acceptées : catégorie (Mobilier, Cartes, Montre, Autre), état (Neuf, Très bon, Bon, À nettoyer, À retapisser, À réviser), statut (Acheté, En préparation, Chez prestataire, En vente, Réservé). Une pièce déjà vendue s'importe « En vente », puis on enregistre sa vente dans l'application.

## Mettre en ligne

Le guide pas à pas (serveur, adresse, HTTPS, sauvegardes, restauration) est dans [docs/deploiement.md](docs/deploiement.md).

## Commandes utiles

| Commande | Effet |
| --- | --- |
| `make test` | Lance les tests du backend (pytest) |
| `make lint` | Vérifie le style et les types (back et front) |
| `make migrate` | Applique les migrations de la base |
| `make migration m="message"` | Génère une migration à partir des modèles |
| `make import f=fichier.csv` | Vérifie un fichier de stock à importer (`appliquer=1` pour l'importer) |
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
