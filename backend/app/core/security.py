"""Hachage des mots de passe (bcrypt) et jetons de connexion (JWT)."""

import base64
import hashlib
from datetime import UTC, datetime, timedelta

import bcrypt
import jwt

from app.core.config import get_config

ALGORITHM = "HS256"


def _prepare(password: str) -> bytes:
    # bcrypt ignore ou refuse tout ce qui dépasse 72 octets : on condense d'abord en SHA-256.
    return base64.b64encode(hashlib.sha256(password.encode("utf-8")).digest())


def hash_password(password: str) -> str:
    return bcrypt.hashpw(_prepare(password), bcrypt.gensalt()).decode("ascii")


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return bcrypt.checkpw(_prepare(password), password_hash.encode("ascii"))
    except ValueError:
        return False


def create_access_token(user_id: int, *, now: datetime | None = None) -> str:
    config = get_config()
    issued_at = now or datetime.now(UTC)
    payload = {
        "sub": str(user_id),
        "iat": issued_at,
        "exp": issued_at + timedelta(days=config.jwt_expire_days),
    }
    return jwt.encode(payload, config.jwt_secret, algorithm=ALGORITHM)


def decode_access_token(token: str) -> int | None:
    """Renvoie l'identifiant utilisateur, ou None si le jeton est invalide ou expiré."""
    try:
        payload = jwt.decode(token, get_config().jwt_secret, algorithms=[ALGORITHM])
        return int(payload["sub"])
    except (jwt.PyJWTError, KeyError, ValueError):
        return None
