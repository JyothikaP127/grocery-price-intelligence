from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.user import User


def get_by_id(db: Session, user_id: int) -> User | None:
    return db.get(User, user_id)


def get_by_email(db: Session, email: str) -> User | None:
    stmt = select(User).where(User.email == email.lower().strip())
    return db.execute(stmt).scalar_one_or_none()


def create_user(db: Session, *, email: str, password_hash: str, full_name: str | None) -> User:
    user = User(email=email.lower().strip(), password_hash=password_hash, full_name=full_name)
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def update_full_name(db: Session, user: User, full_name: str | None) -> User:
    user.full_name = full_name
    db.commit()
    db.refresh(user)
    return user
