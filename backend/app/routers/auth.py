from fastapi import APIRouter, HTTPException, Request, status

from app.core.config import get_config
from app.core.deps import CurrentUser, DbSession
from app.core.security import create_access_token
from app.schemas.auth import LoginIn, TokenOut, UserOut
from app.services.accounts import authenticate
from app.services.login_guard import client_address, login_guard

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/login", response_model=TokenOut)
def login(payload: LoginIn, request: Request, db: DbSession) -> TokenOut:
    address = client_address(
        request.headers,
        request.client.host if request.client else None,
        trust_forwarded=get_config().vercel,
    )
    wait = login_guard.seconds_to_wait(address)
    if wait:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=f"Trop d'essais. Réessaie dans {wait // 60 + 1} minute(s).",
            headers={"Retry-After": str(wait)},
        )
    user = authenticate(db, payload.email, payload.password)
    if user is None:
        login_guard.record_failure(address)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="E-mail ou mot de passe incorrect.",
        )
    login_guard.record_success(address)
    return TokenOut(access_token=create_access_token(user.id))


@router.get("/me", response_model=UserOut)
def me(user: CurrentUser) -> UserOut:
    return UserOut.model_validate(user)
