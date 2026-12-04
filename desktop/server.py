"""Serveur de l'application Mac : l'interface compilée et l'API sur un seul port.

/api/... va à l'API (même point d'entrée que sur Vercel, qui retire le préfixe). Toute autre
adresse sert un fichier de frontend/dist, ou la page d'entrée (application à page unique).

Lancé par desktop/start.sh : uvicorn server:app --app-dir desktop
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from api.index import PREFIX  # noqa: E402
from api.index import app as api_app  # noqa: E402
from starlette.exceptions import HTTPException  # noqa: E402
from starlette.responses import PlainTextResponse, Response  # noqa: E402
from starlette.staticfiles import StaticFiles  # noqa: E402
from starlette.types import ASGIApp, Receive, Scope, Send  # noqa: E402

DIST = ROOT / "frontend" / "dist"


class Frontend(StaticFiles):
    """Fichiers de l'interface ; une adresse inconnue renvoie la page d'entrée."""

    async def get_response(self, path: str, scope: Scope) -> Response:
        is_asset = path == "assets" or path.startswith("assets/")
        try:
            response = await super().get_response(path, scope)
        except HTTPException as error:
            # Un fichier au nom unique absent répond 404 (et non l'interface). Sans application
            # Starlette autour, l'erreur doit devenir une réponse ici.
            if error.status_code != 404 or is_asset:
                return PlainTextResponse(error.detail, error.status_code, headers=error.headers)
            response = await super().get_response("index.html", scope)
            is_asset = False
        if is_asset:
            response.headers["Cache-Control"] = "public, max-age=31536000, immutable"
        else:
            response.headers["Cache-Control"] = "no-cache"
        response.headers["X-Content-Type-Options"] = "nosniff"
        return response


def make_app(dist: Path) -> ASGIApp:
    frontend = Frontend(directory=dist, check_dir=False)

    async def app(scope: Scope, receive: Receive, send: Send) -> None:
        path = scope.get("path", "")
        is_api = path == PREFIX or path.startswith(PREFIX + "/")
        # Le cycle de vie (création du compte au démarrage) revient à l'API.
        if scope["type"] == "http" and not is_api:
            await frontend(scope, receive, send)
        else:
            await api_app(scope, receive, send)

    return app


app = make_app(DIST)
