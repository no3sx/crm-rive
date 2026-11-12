"""Compte utilisateur : vérification des identifiants et compte unique de la V1."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import hash_password, verify_password
from app.models.user import User
from app.services.settings import ensure_settings


def normalize_email(email: str) -> str:
    return email.strip().lower()


def get_user_by_email(db: Session, email: str) -> User | None:
    return db.scalar(select(User).where(User.email == normalize_email(email)))


def authenticate(db: Session, email: str, password: str) -> User | None:
    user = get_user_by_email(db, email)
    if user is None or not verify_password(password, user.password_hash):
        return None
    return user


def sync_admin_user(db: Session, email: str, password: str) -> User:
    """Aligne le compte unique de la V1 sur le .env (e-mail et mot de passe).

    Le compte reçoit ses réglages fiscaux par défaut s'il n'en a pas encore.

    Si l'e-mail du .env change, le compte existant est renommé : les données restent rattachées
    au même utilisateur au lieu de se retrouver orphelines sur un ancien compte.
    """
    user = get_user_by_email(db, email)
    if user is None:
        existing = db.scalars(select(User).limit(2)).all()
        if len(existing) == 1:
            user = existing[0]
            user.email = normalize_email(email)
        else:
            user = User(email=normalize_email(email), password_hash=hash_password(password))
            db.add(user)
    if not verify_password(password, user.password_hash):
        user.password_hash = hash_password(password)
    db.commit()
    ensure_settings(db, user.id)
    return user
