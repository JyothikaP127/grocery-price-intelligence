from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.models.favorite import Favorite


def list_for_user(db: Session, user_id: int) -> list[Favorite]:
    stmt = (
        select(Favorite)
        .options(joinedload(Favorite.product))
        .where(Favorite.user_id == user_id)
        .order_by(Favorite.created_at.desc())
    )
    return list(db.execute(stmt).scalars().all())


def get(db: Session, *, user_id: int, product_id: int) -> Favorite | None:
    stmt = select(Favorite).where(Favorite.user_id == user_id, Favorite.product_id == product_id)
    return db.execute(stmt).scalar_one_or_none()


def create(db: Session, *, user_id: int, product_id: int) -> Favorite:
    favorite = Favorite(user_id=user_id, product_id=product_id)
    db.add(favorite)
    db.commit()
    db.refresh(favorite)
    return favorite


def delete(db: Session, favorite: Favorite) -> None:
    db.delete(favorite)
    db.commit()
