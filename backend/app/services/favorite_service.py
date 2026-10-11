from sqlalchemy.orm import Session

from app.models.favorite import Favorite
from app.repositories import favorite_repo, product_repo
from app.services.exceptions import NotFoundError


def list_favorites(db: Session, *, user_id: int) -> list[Favorite]:
    return favorite_repo.list_for_user(db, user_id)


def add_favorite(db: Session, *, user_id: int, product_id: int) -> Favorite:
    if product_repo.get_product(db, product_id) is None:
        raise NotFoundError(f"Product {product_id} not found")

    existing = favorite_repo.get(db, user_id=user_id, product_id=product_id)
    if existing is not None:
        return existing  # idempotent: adding an already-favorited product is a no-op, not an error
    return favorite_repo.create(db, user_id=user_id, product_id=product_id)


def remove_favorite(db: Session, *, user_id: int, product_id: int) -> None:
    """Idempotent: removing a product that isn't favorited is not an error
    — the caller's desired end state (not favorited) is already true."""
    existing = favorite_repo.get(db, user_id=user_id, product_id=product_id)
    if existing is not None:
        favorite_repo.delete(db, existing)


def is_favorite(db: Session, *, user_id: int, product_id: int) -> bool:
    return favorite_repo.get(db, user_id=user_id, product_id=product_id) is not None
