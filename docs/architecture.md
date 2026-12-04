# Architecture

CRM Rive is a single-page application in front of a JSON API. The API owns every business rule; the interface only collects input and displays what the API computes.

```
┌──────────────────────┐        ┌───────────────────────────────────────────────┐
│ React SPA            │ /api/* │ FastAPI                                       │
│ TanStack Query cache ├───────▶│ routers ──▶ services ──▶ models ──▶ PostgreSQL │
│ no calculations      │  JSON  │ (HTTP)      (rules)      (SQLAlchemy)          │
└──────────────────────┘        └───────────────────────────────────────────────┘
```

In development, Vite proxies `/api/*` to the API, so a phone on the local network only needs the interface port. In production, Caddy (or Vercel, or the macOS app's local server) plays the same role.

## Backend

```
backend/app/
  main.py      application, lifespan (account sync), error handlers, router registration
  core/        configuration (.env), database engine and session, password hashing and JWT,
               FastAPI dependencies (current user, database session)
  models/      one file per table, enums in models/enums.py
  schemas/     Pydantic models for requests and responses
  routers/     one file per resource; validation and HTTP mapping only
  services/    business logic, one module per concern
  scripts/     command-line entry points (stock import, demo data, photo migration)
  tests/       pytest suite
```

### Layering rules

- **Routers contain no rules.** A route parses the request, calls a service and returns its result.
- **Services raise domain errors**, `NotFoundError`, `ConflictError` and `InvalidError` (`services/errors.py`), with a user-facing French message. `main.py` maps them to 404, 409 and 422. Request validation errors are also rewritten as one readable sentence in `detail`.
- **Computed values are produced once, on the server.** Cost price, total expenses, days in stock, cover photo URL (`services/item_views.py`), net of a sale (`services/sale_views.py`), monthly totals, thresholds: the frontend renders them as received.

### Main services

| Module | Responsibility |
| --- | --- |
| `margin.py` | Rates in force at a date (normal or ACRE), levies, net of a sale, maximum purchase price, break-even price. Pure functions. |
| `items.py`, `lots.py`, `expenses.py`, `photos.py` | Stock management: register numbering, status transitions, lot price split, expenses, photos. |
| `sales.py`, `sales_summary.py`, `sales_csv.py` | Selling with frozen rates, cancellation, monthly totals, CSV export. |
| `thresholds.py` | VAT franchise and micro-enterprise ceilings, creation-year pro-rata, DAC7 per channel. |
| `urssaf.py` | Next declaration period and due date, estimated contributions. |
| `alerts.py`, `dashboard.py`, `projection.py` | Dashboard indicators, stock and fiscal alerts, projected revenue of unsold stock. |
| `register.py`, `register_export.py` | Second-hand goods register, PDF and CSV export. |
| `price_references.py`, `price_stats.py`, `simulate.py` | Market price records, median statistics, pre-purchase simulator. |
| `stock_import.py`, `stock_import_apply.py` | CSV import: parsing and validation, then writing through the regular services. |
| `storage.py` | Photo storage on disk or in the database, signed photo URLs. |
| `settings.py` | Default fiscal settings: the only place in the code where rates and thresholds appear. |
| `login_guard.py`, `accounts.py` | Login rate limiting, single account synchronised from the environment. |

## Data conventions

- **Amounts are integer cents**; **rates are integer basis points** (1 bp = 0.01 %, so 12.3 % is stored as `1230`, columns suffixed `_bp`). Every levy is rounded to the nearest cent, then summed.
- **Enumerations** (status, condition, category…) are Python `StrEnum`s stored as plain strings with accent-free identifiers (`en_vente`, `tres_bon`). French labels live in the frontend.
- **Every business table has a `user_id`**, including photos, to make multi-tenancy a routing concern rather than a migration.
- **Fiscal settings are stored per user** (`settings` table). Rates applied to a sale are copied onto the sale when it is recorded.

### Tables

| Table | Content |
| --- | --- |
| `users` | Single account, synchronised at startup from `ADMIN_EMAIL` / `ADMIN_PASSWORD`. |
| `settings` | Rates, thresholds, ACRE end date, activity start date, alert levels, business name and SIRET. |
| `items` | One piece sold in one go: description, status, purchase information, prices, register number, optional lot. |
| `lots` | Pieces bought together for a single price, split across the pieces. |
| `item_photos` | Photos of a piece and supporting documents (screenshots of the conversation with the seller). |
| `expenses` | Costs attached to a piece (transport, cleaning, upholstery…) or general costs. |
| `sales` | Sale price, shipping charged and paid, platform fees, channel, frozen rates, cancellation. |
| `other_revenues` | Service revenue, needed for the thresholds of a mixed activity. |
| `price_references` | Market prices observed per model (listings and confirmed sales). |
| `leads` | Reserved for a future listing-detection feature. |
| `stored_files` | Photo bytes when photos are stored in the database (serverless hosting). |

## Frontend

```
frontend/src/
  api/         fetch client (token, error messages) and TanStack Query hooks per resource
  components/  shared components (buttons, fields, cards, layout, logo)
  features/    UI by domain: stock, sales, dashboard, simulator, settings
  pages/       one component per route
  lib/         formatting, theme, token storage
```

- **Server state** is handled by TanStack Query; mutations invalidate the affected queries.
- **Mobile first**: bottom navigation on phones, quick add designed for use during a pickup, photos resized in the browser (1600 px JPEG) before upload.
- **Light and dark themes**, following the system by default.
- The live simulator on a piece calls `POST /simulate` as the user types; no formula exists in the frontend.

## Security

- Passwords hashed with bcrypt; JWT access tokens valid 30 days.
- Login blocked for an IP address after 8 failures in 15 minutes.
- Photos are served through **signed URLs** (HMAC derived from the JWT secret, valid until the end of the next day); without a valid signature the API answers 404.
- In production the API refuses to start with a short JWT secret or a weak or example password, and the OpenAPI documentation is disabled.
- Strict security headers and content security policy at the edge (Caddy or Vercel); search engines are told not to index the tool.

## Testing

- `make test` runs the pytest suite against a dedicated PostgreSQL database (`crm_rive_test`), created automatically and built with the Alembic migrations.
- Calculation services are tested as pure functions, including the reference cases from [business-rules.md](business-rules.md); routes are tested end to end through FastAPI's test client.
- CI (GitHub Actions) runs Ruff and pytest against a PostgreSQL service, then oxlint, the TypeScript compiler and the production build of the interface.

## Deployment targets

| Target | How it works |
| --- | --- |
| Server | `docker-compose.prod.yml`: PostgreSQL (not exposed), API image running migrations at startup, Caddy serving the built interface with automatic HTTPS and proxying `/api`, nightly backup container. |
| Vercel | `api/index.py` exposes the FastAPI app as a Python function and strips the `/api` prefix; photos are stored in PostgreSQL (`STORAGE_BACKEND=database`); connections are opened without a pool. |
| macOS | `desktop/`: a Swift (WebKit) window starts Docker, the database, migrations and a single local server (`desktop/server.py`) serving both the interface and the API. |
