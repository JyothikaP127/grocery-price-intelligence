from datetime import datetime, timezone

from fastapi import APIRouter, Cookie, Depends, Response, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.config import get_settings
from app.db.session import get_db
from app.models.user import User
from app.repositories import user_repo
from app.schemas.auth import AccessTokenResponse, LoginRequest, RegisterRequest
from app.schemas.user import UpdateProfileRequest, UserOut
from app.services import auth_service
from app.services.auth_service import IssuedTokens
from app.services.exceptions import AuthenticationError

router = APIRouter(prefix="/auth", tags=["auth"])


def _set_refresh_cookie(response: Response, issued: IssuedTokens) -> None:
    settings = get_settings()
    response.set_cookie(
        key=settings.refresh_cookie_name,
        value=issued.refresh_token,
        max_age=settings.refresh_token_expire_days * 24 * 3600,
        path=settings.refresh_cookie_path,
        httponly=True,
        secure=settings.is_production,
        samesite="none" if settings.is_production else "lax",
    )


def _clear_refresh_cookie(response: Response) -> None:
    settings = get_settings()
    response.delete_cookie(
        key=settings.refresh_cookie_name,
        path=settings.refresh_cookie_path,
        httponly=True,
        secure=settings.is_production,
        samesite="none" if settings.is_production else "lax",
    )


def _token_response(user: User, issued: IssuedTokens) -> AccessTokenResponse:
    expires_in = int((issued.access_expires_at - datetime.now(timezone.utc)).total_seconds())
    return AccessTokenResponse(
        access_token=issued.access_token,
        expires_in=max(expires_in, 0),
        user=UserOut.model_validate(user),
    )


@router.post("/register", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, db: Session = Depends(get_db)):
    user = auth_service.register(db, email=payload.email, password=payload.password, full_name=payload.full_name)
    return user


@router.post("/login", response_model=AccessTokenResponse)
def login(payload: LoginRequest, response: Response, db: Session = Depends(get_db)):
    user, issued = auth_service.login(db, email=payload.email, password=payload.password)
    _set_refresh_cookie(response, issued)
    return _token_response(user, issued)


@router.post("/refresh", response_model=AccessTokenResponse)
def refresh(
    response: Response,
    db: Session = Depends(get_db),
    refresh_token: str | None = Cookie(default=None, alias="refresh_token"),
):
    if not refresh_token:
        raise AuthenticationError("Missing refresh token")
    user, issued = auth_service.refresh(db, raw_refresh_token=refresh_token)
    _set_refresh_cookie(response, issued)
    return _token_response(user, issued)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(
    response: Response,
    db: Session = Depends(get_db),
    refresh_token: str | None = Cookie(default=None, alias="refresh_token"),
):
    auth_service.logout(db, raw_refresh_token=refresh_token)
    _clear_refresh_cookie(response)
    return None


@router.get("/me", response_model=UserOut)
def me(current_user: User = Depends(get_current_user)):
    return current_user


@router.patch("/me", response_model=UserOut)
def update_me(
    payload: UpdateProfileRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return user_repo.update_full_name(db, current_user, payload.full_name)
