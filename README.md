<p align="center">
  <img src="frontend/public/favicon.svg" width="88" alt="RIVE logo">
</p>

<h1 align="center">CRM Rive</h1>

<p align="center">
  Inventory, margin and compliance tool for a French second-hand resale micro-business<br>
  (design furniture, trading cards, watches).
</p>

<p align="center">
  <a href="https://github.com/no3sx/crm-rive/actions/workflows/ci.yml"><img src="https://github.com/no3sx/crm-rive/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
  <img src="https://img.shields.io/badge/python-3.12-3776ab" alt="Python 3.12">
  <img src="https://img.shields.io/badge/FastAPI-SQLAlchemy%202-009688" alt="FastAPI">
  <img src="https://img.shields.io/badge/React%2019-TypeScript-3178c6" alt="React 19 and TypeScript">
  <img src="https://img.shields.io/badge/PostgreSQL-17-336791" alt="PostgreSQL">
</p>

![Dashboard](docs/screenshots/dashboard.png)

## Why

In a French micro-enterprise, social contributions are levied on **revenue, not on margin**. A piece bought €1,400 and resold €2,400 does not earn €1,000: after contributions, repairs, platform fees and shipping, the real figure can be half of that. On top of that, a reseller has to watch VAT and turnover thresholds, the DAC7 platform-reporting limits, URSSAF declaration deadlines, and keep the legally required second-hand goods register.

CRM Rive replaces the spreadsheet and answers, at any time and from a phone:

- what is in stock and how much cash is tied up in it;
- what each sale **actually** earns after every levy and cost;
- what is the maximum price worth paying for a piece before buying it;
- how close the business is to each fiscal threshold;
- what the register looks like, ready to print.

## Features

| Area | What it does |
| --- | --- |
| **Stock** | Pieces and lots (purchase price split across pieces), statuses from purchase to sale, per-piece expenses, photos and supporting documents, quick add designed for one-handed use on a phone. |
| **Net per sale** | Social contributions, training levy and optional income-tax withholding on revenue, reduced ACRE rates by sale date, cost price, platform fees and shipping. Rates are **frozen on each sale**: changing settings never rewrites history. |
| **Simulator** | Before buying: net result, maximum purchase price to reach a target net, break-even price, and market statistics (median, min, max) from recorded price references. |
| **Dashboard** | Net of the month and year, capital in stock, average net per piece and days to sell, net by channel, stock projection at listed and target prices, alerts. |
| **Compliance** | VAT franchise and micro-enterprise ceilings (pro-rated in the creation year), DAC7 thresholds per sales channel, URSSAF declaration reminder with estimated contributions. |
| **Register** | Second-hand goods register numbered without gaps; cancelled lines are kept with their note. PDF (A4 landscape) and CSV export. |
| **Import** | Existing stock imported from a semicolon-separated CSV, dry run first, safe to re-run. |
| **Everywhere** | Mobile-first French interface, light and dark themes, installable on the home screen; native macOS wrapper. |

## Screenshots

<table>
  <tr>
    <td width="33%"><img src="docs/screenshots/mobile-dashboard.png" alt="Dashboard on a phone, dark theme"></td>
    <td width="33%"><img src="docs/screenshots/mobile-item.png" alt="Live price simulator on a piece"></td>
    <td width="33%"><img src="docs/screenshots/mobile-add.png" alt="Quick add form"></td>
  </tr>
  <tr>
    <td align="center">Dashboard (dark theme)</td>
    <td align="center">Live simulator on a piece</td>
    <td align="center">Quick add</td>
  </tr>
</table>

| Net breakdown of a sale | Sales, monthly totals and CSV export |
| --- | --- |
| ![Net breakdown of a sale](docs/screenshots/item-sold.png) | ![Sales](docs/screenshots/sales.png) |

![Second-hand goods register](docs/screenshots/register.png)

All screenshots use the fictional demo dataset (`make demo`).

## Tech stack

| Layer | Technologies |
| --- | --- |
| Backend | Python 3.12, FastAPI, SQLAlchemy 2, Alembic, Pydantic v2, PyJWT, bcrypt, ReportLab |
| Frontend | React 19, TypeScript, Vite, Tailwind CSS v4, TanStack Query, React Router |
| Database | PostgreSQL (Docker Compose locally) |
| Quality | pytest on a real PostgreSQL database, Ruff, oxlint, `tsc`, GitHub Actions |
| Delivery | Docker images + Caddy (automatic HTTPS), Vercel serverless, macOS app (Swift, WebKit) |

## Architecture

```
React SPA ──/api──▶ FastAPI routers ──▶ services ──▶ SQLAlchemy models ──▶ PostgreSQL
 (display only)      (HTTP, no rules)    (all business logic, unit-tested)
```

Key decisions:

- **Money as integer cents, rates as integer basis points** (12.3 % = `1230`): no floating-point rounding anywhere.
- **All calculations live in `backend/app/services/`** and are covered by tests. Routes only translate HTTP; the frontend displays values computed by the API and never recomputes them.
- **Fiscal rates and thresholds are data, not code**: stored per user in a `settings` table, so a new tax year is a settings change.
- **Ready for several users**: every business table carries a `user_id`, even though the first version has a single account.
- **Tests run against PostgreSQL**, with the schema built by the Alembic migrations, so migrations are tested too.

Details in [docs/architecture.md](docs/architecture.md); the fiscal and business rules, with worked examples, in [docs/business-rules.md](docs/business-rules.md).

## Getting started

Requirements: Docker Desktop, Python 3.12+, Node 20+.

```bash
make install   # Python virtualenv, npm packages, .env with a random JWT secret
               # then set ADMIN_EMAIL and ADMIN_PASSWORD in .env
make dev       # PostgreSQL, migrations, API on :8001, interface on :5173
```

Open <http://localhost:5173>. The interactive API documentation is at <http://localhost:8001/docs>.

### Try it with demo data

```bash
make demo      # separate database filled with fictional data, served on :5190
```

Sign in at <http://localhost:5190> with `demo@example.com` / `demo-password`. Your working database is never touched.

## Commands

| Command | Effect |
| --- | --- |
| `make dev` | Start the database, apply migrations, run the API and the interface |
| `make test` | Backend test suite (pytest, dedicated test database created automatically) |
| `make lint` | Ruff (backend), oxlint and TypeScript (frontend) |
| `make migration m="…"` | Generate an Alembic migration from the models |
| `make import f=file.csv [appliquer=1]` | Check, then import, an existing stock file ([template](import/modele_stock.csv)) |
| `make demo` | Run the app on a fictional dataset |
| `make app` | Build and install the macOS app |
| `make prod` | Build and start the production stack (on the server) |

## Deployment

Three targets share the same code base:

- **Server (VPS)**: Docker Compose with Caddy for automatic HTTPS, nightly database and photo backups, one-command restore.
- **Vercel**: the API runs as a Python serverless function, photos are stored in PostgreSQL (no persistent disk).
- **macOS app**: a native window that starts the whole stack with a double click.

See [docs/deployment.md](docs/deployment.md).

## Project structure

```
backend/
  app/
    core/        configuration, database session, security, dependencies
    models/      one SQLAlchemy model per table
    schemas/     Pydantic request and response models
    routers/     HTTP routes, no business rules
    services/    business logic and calculations
    scripts/     stock import, demo data, photo migration
    tests/       pytest suite
  alembic/       database migrations
frontend/src/
  api/           typed API client and TanStack Query hooks
  components/    shared UI components
  features/      UI by domain (stock, sales, dashboard, simulator, settings)
  pages/         one component per route
  lib/           formatting, theme, token storage
api/             Vercel entry point
deploy/          Caddy configuration, web image, backup and restore scripts
desktop/         macOS app (Swift) and its local server
docs/            architecture, business rules, deployment
```
