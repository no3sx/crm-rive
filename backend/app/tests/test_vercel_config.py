"""Configuration Vercel : cohérente avec le reste du projet."""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]


def packages(path: Path) -> list[str]:
    lines = path.read_text().splitlines()
    return [line.strip() for line in lines if line.strip() and not line.startswith("#")]


def test_vercel_requirements_match_the_api() -> None:
    assert packages(ROOT / "requirements.txt") == packages(ROOT / "backend" / "requirements.txt")


def test_private_files_are_never_uploaded() -> None:
    ignored = packages(ROOT / ".vercelignore")
    for entry in (".env", ".env.*", "import", "uploads", "backups", "sauvegardes"):
        assert entry in ignored


def test_api_requests_reach_the_python_function() -> None:
    config = json.loads((ROOT / "vercel.json").read_text())
    assert config["rewrites"][0] == {"source": "/api/:path*", "destination": "/api/index"}
    assert "api/index.py" in config["functions"]
