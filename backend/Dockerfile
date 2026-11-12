# Image de production de l'API.
FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY alembic.ini ./
COPY alembic ./alembic
COPY app ./app

# L'API ne tourne pas en administrateur ; le dossier des photos lui appartient.
RUN useradd --create-home --uid 10001 app \
    && mkdir -p /data/uploads \
    && chown -R app:app /data
USER app

EXPOSE 8000
# Les migrations sont appliquées à chaque démarrage. L'adresse du visiteur est lue dans les
# en-têtes posés par Caddy : le port 8000 n'est joignable que depuis le réseau interne.
CMD ["sh", "-c", "alembic upgrade head && exec uvicorn app.main:app --host 0.0.0.0 --port 8000 --proxy-headers --forwarded-allow-ips '*'"]
