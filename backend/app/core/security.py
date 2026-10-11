"""Password hashing, JWT access tokens, and opaque refresh-token handling.

Deliberately NOT a custom crypto implementation: password hashing uses the
`bcrypt` library directly, and access tokens use `PyJWT` (HS256). Refresh
tokens are opaque random strings; only their SHA-256 hash is ever persisted
(see app/models/refresh_token.py), so a database compromise alone does not
yield a usable refresh token.
"""
import hashlib
import secrets
from datetime import datetime, timedelta, timezone

import bcrypt
import jwt

from app.core.config import get_settings

ACCESS_TOKEN_TYPE = "access"

# A fixed dummy hash verified against when a login email doesn't exist, so
# the bcrypt-compare cost is paid either way and timing doesn't reveal
# whether the account exists.
_DUMMY_PASSWORD_HASH = bcrypt.hashpw(b"not-a-real-password", bcrypt.gensalt()).decode("utf-8")


def hash_password(plain_password: str) -> str:
    return bcrypt.hashpw(plain_password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_password(plain_password: str, password_hash: str | None) -> bool:
    target = password_hash or _DUMMY_PASSWORD_HASH
    try:
        return bcrypt.checkpw(plain_password.encode("utf-8"), target.encode("utf-8"))
    except ValueError:
        # Malformed hash — never happens for real rows, but fail closed.
        return False


def create_access_token(user_id: int) -> tuple[str, datetime]:
    settings = get_settings()
    now = datetime.now(timezone.utc)
    expires_at = now + timedelta(minutes=settings.access_token_expire_minutes)
    payload = {
        "sub": str(user_id),
        "type": ACCESS_TOKEN_TYPE,
        "iat": now,
        "exp": expires_at,
    }
    token = jwt.encode(payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)
    return token, expires_at


def decode_access_token(token: str) -> int:
    """Returns the user_id from a valid access token, or raises jwt.PyJWTError."""
    settings = get_settings()
    payload = jwt.decode(token, settings.jwt_secret_key, algorithms=[settings.jwt_algorithm])
    if payload.get("type") != ACCESS_TOKEN_TYPE:
        raise jwt.InvalidTokenError("not an access token")
    return int(payload["sub"])


def generate_refresh_token() -> str:
    """A high-entropy opaque string — not a JWT, carries no claims."""
    return secrets.token_urlsafe(48)


def hash_refresh_token(raw_token: str) -> str:
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()
