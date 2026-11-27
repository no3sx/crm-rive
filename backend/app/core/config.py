"""Configuration technique lue dans le fichier .env à la racine du projet.

À ne pas confondre avec la table `settings`, qui porte les taux et seuils fiscaux.
"""

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT_DIR = Path(__file__).resolve().parents[3]

# Valeur d'exemple de .env.example : l'API refuse de créer un compte avec ce mot de passe.
PLACEHOLDER_PASSWORD = "change-moi"
MIN_SECRET_LENGTH = 32
MIN_PASSWORD_LENGTH = 12


class AppConfig(BaseSettings):
    model_config = SettingsConfigDict(env_file=ROOT_DIR / ".env", extra="ignore")

    # « production » : contrôles de sécurité renforcés, documentation de l'API masquée.
    environment: Literal["development", "production"] = "development"

    database_url: str = "postgresql+psycopg://crm_rive:crm_rive@localhost:5433/crm_rive"
    test_database_url: str | None = None

    jwt_secret: str
    jwt_expire_days: int = 30

    admin_email: str | None = None
    admin_password: str | None = None

    upload_dir: Path = ROOT_DIR / "uploads"
    # « local » : photos sur disque. « database » : photos en base, pour un hébergement sans
    # disque permanent (Vercel).
    storage_backend: Literal["local", "database"] = "local"
    # Posée automatiquement par Vercel : connexions sans pool, adresse du visiteur dans les
    # en-têtes transmis par Vercel.
    vercel: bool = False

    @field_validator("database_url")
    @classmethod
    def use_psycopg_driver(cls, url: str) -> str:
        """Les hébergeurs fournissent « postgres://… » : SQLAlchemy doit utiliser psycopg 3."""
        for prefix in ("postgres://", "postgresql://"):
            if url.startswith(prefix):
                return "postgresql+psycopg://" + url.removeprefix(prefix)
        return url


def production_problems(config: AppConfig) -> list[str]:
    """Ce qui empêche une mise en ligne sûre. Liste vide hors production ou si tout est bon."""
    if config.environment != "production":
        return []
    problems = []
    if len(config.jwt_secret) < MIN_SECRET_LENGTH or config.jwt_secret == PLACEHOLDER_PASSWORD:
        problems.append(
            f"JWT_SECRET doit faire au moins {MIN_SECRET_LENGTH} caractères aléatoires "
            "(openssl rand -hex 32)."
        )
    if not config.admin_email or not config.admin_password:
        problems.append("ADMIN_EMAIL et ADMIN_PASSWORD doivent être renseignés.")
    elif (
        config.admin_password == PLACEHOLDER_PASSWORD
        or len(config.admin_password) < MIN_PASSWORD_LENGTH
    ):
        problems.append(
            f"ADMIN_PASSWORD doit faire au moins {MIN_PASSWORD_LENGTH} caractères "
            "et ne pas être la valeur d'exemple."
        )
    return problems


@lru_cache
def get_config() -> AppConfig:
    return AppConfig()
