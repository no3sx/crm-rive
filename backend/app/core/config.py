"""Configuration technique lue dans le fichier .env à la racine du projet.

À ne pas confondre avec la table `settings`, qui porte les taux et seuils fiscaux.
"""

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT_DIR = Path(__file__).resolve().parents[3]

# Valeur d'exemple de .env.example : l'API refuse de créer un compte avec ce mot de passe.
PLACEHOLDER_PASSWORD = "change-moi"


class AppConfig(BaseSettings):
    model_config = SettingsConfigDict(env_file=ROOT_DIR / ".env", extra="ignore")

    database_url: str = "postgresql+psycopg://crm_rive:crm_rive@localhost:5433/crm_rive"
    test_database_url: str | None = None

    jwt_secret: str
    jwt_expire_days: int = 30

    admin_email: str | None = None
    admin_password: str | None = None

    upload_dir: Path = ROOT_DIR / "uploads"


@lru_cache
def get_config() -> AppConfig:
    return AppConfig()
