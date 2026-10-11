from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.category import Category


def list_categories(db: Session, *, active_only: bool = True) -> list[Category]:
    stmt = select(Category).order_by(Category.name)
    if active_only:
        stmt = stmt.where(Category.is_active.is_(True))
    return list(db.execute(stmt).scalars().all())


def get_category(db: Session, category_id: int) -> Category | None:
    return db.get(Category, category_id)
