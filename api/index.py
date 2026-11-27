"""Point d'entrée de l'API sur Vercel : une fonction Python qui sert l'application FastAPI.

Vercel transmet les requêtes /api/... telles quelles ; l'API, elle, ne connaît pas ce préfixe
(en local, c'est le relais de Vite qui le retire). On le retire donc ici.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "backend"))

from app.main import app as backend_app  # noqa: E402

PREFIX = "/api"


async def app(scope, receive, send):  # type: ignore[no-untyped-def]
    if scope["type"] in ("http", "websocket"):
        path = scope.get("path", "")
        if path == PREFIX or path.startswith(PREFIX + "/"):
            raw = scope.get("raw_path") or path.encode()
            scope = {
                **scope,
                "path": path[len(PREFIX) :] or "/",
                "raw_path": raw[len(PREFIX) :] or b"/",
            }
    await backend_app(scope, receive, send)
