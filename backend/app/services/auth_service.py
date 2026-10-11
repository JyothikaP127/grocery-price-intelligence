from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

import jwt
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import (
    create_access_token,
    decode_access_token,
    generate_refresh_token,
    hash_password,
    hash_refresh_token,
    verify_password,
)
from app.models.user import User
from app.repositories import refresh_token_repo, user_repo
from app.services.exceptions import AuthenticationError, ConflictError


@dataclass
class IssuedTokens:
    access_token: str
    access_expires_at: datetime
    refresh_token: str
    refresh_expires_at: datetime


def register(db: Session, *, email: str, password: str, full_name: str | None) -> User:
    if user_repo.get_by_email(db, email) is not None:
        raise ConflictError("Email is already registered")
    password_hash = hash_password(password)
    return user_repo.create_user(db, email=email, password_hash=password_hash, full_name=full_name)


def authenticate(db: Session, *, email: str, password: str) -> User:
    """Generic failure message and a constant-cost password check regardless
    of whether the email exists, so the endpoint can't be used to enumerate
    registered accounts."""
    user = user_repo.get_by_email(db, email)
    password_ok = verify_password(password, user.password_hash if user else None)

    if user is None or not password_ok or not user.is_active:
        raise AuthenticationError("Incorrect email or password")
    return user


def _issue_tokens(db: Session, user: User) -> IssuedTokens:
    settings = get_settings()
    now = datetime.now(timezone.utc)

    access_token, access_expires_at = create_access_token(user.id)

    raw_refresh_token = generate_refresh_token()
    refresh_expires_at = now + timedelta(days=settings.refresh_token_expire_days)
    refresh_token_repo.create(
        db,
        user_id=user.id,
        token_hash=hash_refresh_token(raw_refresh_token),
        issued_at=now,
        expires_at=refresh_expires_at,
    )

    return IssuedTokens(
        access_token=access_token,
        access_expires_at=access_expires_at,
        refresh_token=raw_refresh_token,
        refresh_expires_at=refresh_expires_at,
    )


def login(db: Session, *, email: str, password: str) -> tuple[User, IssuedTokens]:
    user = authenticate(db, email=email, password=password)
    return user, _issue_tokens(db, user)


def refresh(db: Session, *, raw_refresh_token: str) -> tuple[User, IssuedTokens]:
    now = datetime.now(timezone.utc)
    token_hash = hash_refresh_token(raw_refresh_token)
    token = refresh_token_repo.get_by_hash(db, token_hash)

    if token is None:
        raise AuthenticationError("Invalid refresh token")

    if token.revoked_at is not None:
        # Reuse of an already-rotated-out (or logged-out) token: treat as a
        # potential theft and kill every active session for this user.
        refresh_token_repo.revoke_all_for_user(db, token.user_id, now=now)
        raise AuthenticationError("Refresh token has been revoked")

    if token.expires_at < now:
        raise AuthenticationError("Refresh token has expired")

    user = user_repo.get_by_id(db, token.user_id)
    if user is None or not user.is_active:
        raise AuthenticationError("Account is inactive")

    issued = _issue_tokens(db, user)
    new_token_hash = hash_refresh_token(issued.refresh_token)
    new_token = refresh_token_repo.get_by_hash(db, new_token_hash)
    refresh_token_repo.revoke(db, token, now=now, replaced_by_id=new_token.id if new_token else None)

    return user, issued


def logout(db: Session, *, raw_refresh_token: str | None) -> None:
    """Idempotent: revoking an already-revoked or unknown token is not an
    error — the client wants to end up logged out either way."""
    if not raw_refresh_token:
        return
    token = refresh_token_repo.get_by_hash(db, hash_refresh_token(raw_refresh_token))
    if token is not None and token.revoked_at is None:
        refresh_token_repo.revoke(db, token, now=datetime.now(timezone.utc))


def get_current_user(db: Session, *, access_token: str) -> User:
    try:
        user_id = decode_access_token(access_token)
    except jwt.PyJWTError as exc:
        raise AuthenticationError("Invalid or expired access token") from exc

    user = user_repo.get_by_id(db, user_id)
    if user is None or not user.is_active:
        raise AuthenticationError("Invalid or expired access token")
    return user
