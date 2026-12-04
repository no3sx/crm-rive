# Deployment

The same code base runs in three ways. Each one has its own data: what is entered locally with `make dev` is not sent online.

| Target | Best for | Data |
| --- | --- | --- |
| [Server (VPS)](#server-vps) | Access from anywhere, full control, nightly backups | PostgreSQL in Docker, photos on disk |
| [Vercel](#vercel) | Free hosting without a server | Managed PostgreSQL (Neon), photos in the database |
| [macOS app](#macos-app) | Daily use on one computer, phone on the same Wi-Fi | Local PostgreSQL, same data as `make dev` |

## Server (VPS)

Requirements: an Ubuntu 24.04 server (2 GB of memory and 20 GB of disk are enough) and a host name pointing to it, for example `app.example.com`. Replace `ubuntu@1.2.3.4` below with your user and server address.

### 1. DNS

Add an `A` record for the host name with the server's IP address, then check it:

```bash
dig +short app.example.com
```

The HTTPS certificate cannot be issued until this returns the server address.

### 2. Server preparation

```bash
ssh ubuntu@1.2.3.4
curl -fsSL https://get.docker.com | sudo sh
sudo usermod -aG docker $USER
sudo apt-get install -y make rsync
sudo ufw allow OpenSSH && sudo ufw allow 80 && sudo ufw allow 443 && sudo ufw enable
exit
```

Log in again so the Docker group membership applies.

### 3. Send the code

From your computer, in the project folder:

```bash
make deploy h=ubuntu@1.2.3.4
```

The first run ends with an error asking for `.env` values: the code has been sent, the server settings do not exist yet.

### 4. Configure and start

```bash
ssh ubuntu@1.2.3.4
cd crm-rive
cp .env.production.example .env
openssl rand -hex 24    # POSTGRES_PASSWORD
openssl rand -hex 32    # JWT_SECRET
nano .env
```

| Variable | Value |
| --- | --- |
| `SITE_ADDRESS` | host name, without `https://` |
| `POSTGRES_PASSWORD` | first generated value |
| `JWT_SECRET` | second generated value |
| `ADMIN_EMAIL` | login e-mail |
| `ADMIN_PASSWORD` | at least 12 characters, no `$` |

```bash
make prod
```

After a minute or two, open `https://app.example.com`. `make prod-logs` shows the logs; "Configuration de production refusée" means a secret is too short or the password is the example one.

### 5. Import existing stock

```bash
scp import/stock_initial.csv ubuntu@1.2.3.4:crm-rive/stock_initial.csv   # from your computer
make import-prod f=stock_initial.csv                                     # on the server: dry run
make import-prod f=stock_initial.csv appliquer=1                         # import
```

### Backups

Every night at 3 a.m. the `backup` container writes to `crm-rive/backups/`:

- `base/`: a compressed `pg_dump`, kept 30 days;
- `photos/`: a copy of all photos.

Backups live on the same server: copy them regularly to your computer with `make backup-pull h=ubuntu@1.2.3.4` (they land in `sauvegardes/`, never committed). `make backup` on the server forces a backup immediately.

To restore (this replaces the whole database):

```bash
cd crm-rive
ls backups/base/
docker compose -f docker-compose.prod.yml stop api
docker compose -f docker-compose.prod.yml run --rm --entrypoint /bin/bash backup \
  /restore.sh /backups/base/crm_rive_2026-11-12_0300.sql.gz
docker compose -f docker-compose.prod.yml start api
```

### Updates

```bash
make deploy h=ubuntu@1.2.3.4
```

The code is sent, images are rebuilt and migrations run when the API restarts. The server's `.env`, photos and backups are never overwritten.

### What protects the server

- HTTPS only, certificate renewed automatically; only ports 80 and 443 are open, the database is not reachable from outside.
- After 8 wrong passwords in 15 minutes, the source IP address is blocked.
- Photos only open through URLs signed by the API, valid two days at most.
- The API refuses to start with a short secret or an example password.
- Search engines are asked not to index the site.

## Vercel

The interface is served as static files and the API runs as a Python serverless function (`api/index.py`). Vercel has no persistent disk, so photos are stored in PostgreSQL.

1. Create a Vercel project from the repository (framework preset: none; `vercel.json` sets the build).
2. Add a PostgreSQL database from the Vercel Marketplace (Neon, free plan, Frankfurt region) and connect it to the project: `DATABASE_URL` is added automatically.
3. Set the environment variables:

   | Variable | Value |
   | --- | --- |
   | `ENVIRONMENT` | `production` |
   | `STORAGE_BACKEND` | `database` |
   | `JWT_SECRET` | `openssl rand -hex 32` |
   | `ADMIN_EMAIL`, `ADMIN_PASSWORD` | login (password of at least 12 characters) |

4. Apply the migrations to the new database (from your computer, with the database's direct connection URL):

   ```bash
   cd backend && DATABASE_URL="postgresql://…" .venv/bin/alembic upgrade head
   ```

5. Deploy: `npx vercel deploy --prod`.

To move existing photos from disk to the database: `DATABASE_URL="postgresql://…" python -m app.scripts.copy_photos_to_db`.

Notes: `requirements.txt` at the root is a copy of `backend/requirements.txt` (Vercel does not follow `-r`; a test keeps both identical). The free Vercel plan is for non-commercial use.

## macOS app

```bash
make app
```

This compiles a small Swift application (WebKit window, no Xcode project needed, only the command-line tools) and installs `CRM Rive.app` in `/Applications`. A double click:

1. starts Docker Desktop if needed, then the database;
2. applies migrations and rebuilds the interface if its sources changed;
3. starts a single local server (`desktop/server.py`, port 5180) serving the interface and the API;
4. opens the tool in its own window.

Closing the window stops the server. The app runs the project from its folder: run `make app` again if the folder moves. Logs are in `~/Library/Logs/CRM Rive/serveur.log`. While the app is open, a phone on the same Wi-Fi can use the tool on port 5180.
