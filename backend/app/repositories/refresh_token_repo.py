from datetime import datetime

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.models.refresh_token import RefreshToken


def get_by_hash(db: Session, token_hash: str) -> RefreshToken | None:
    stmt = select(RefreshToken).where(RefreshToken.token_hash == token_hash)
    return db.execute(stmt).scalar_one_or_none()


def create(db: Session, *, user_id: int, token_hash: str, issued_at: datetime, expires_at: datetime) -> RefreshToken:
    token = RefreshToken(user_id=user_id, token_hash=token_hash, issued_at=issued_at, expires_at=expires_at)
    db.add(token)
    db.commit()
    db.refresh(token)
    return token


def revoke(db: Session, token: RefreshToken, *, now: datetime, replaced_by_id: int | None = None) -> None:
    token.revoked_at = now
    token.replaced_by_id = replaced_by_id
    db.commit()


def revoke_all_for_user(db: Session, user_id: int, *, now: datetime) -> None:
    stmt = (
        update(RefreshToken)
        .where(RefreshToken.user_id == user_id, RefreshToken.revoked_at.is_(None))
        .values(revoked_at=now)
    )
    db.execute(stmt)
    db.commit()
