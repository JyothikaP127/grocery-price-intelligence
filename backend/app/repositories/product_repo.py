from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.models.product import Product


def list_products(
    db: Session,
    *,
    search: str | None = None,
    category_id: int | None = None,
    active_only: bool = True,
    offset: int = 0,
    limit: int = 50,
) -> list[Product]:
    stmt = select(Product).order_by(Product.name)
    if active_only:
        stmt = stmt.where(Product.is_active.is_(True))
    if category_id is not None:
        stmt = stmt.where(Product.category_id == category_id)
    if search:
        stmt = stmt.where(Product.name.ilike(f"%{search}%"))
    stmt = stmt.offset(offset).limit(limit)
    return list(db.execute(stmt).scalars().all())


def get_product(db: Session, product_id: int) -> Product | None:
    stmt = select(Product).options(joinedload(Product.category)).where(Product.id == product_id)
    return db.execute(stmt).scalar_one_or_none()
