from sqlalchemy.orm import Session

from app.models.product import Product
from app.repositories import category_repo, product_repo
from app.services.exceptions import NotFoundError, ValidationError


def list_products(
    db: Session, *, search: str | None = None, category_id: int | None = None, offset: int = 0, limit: int = 50
) -> list[Product]:
    if category_id is not None and category_repo.get_category(db, category_id) is None:
        raise ValidationError(f"category_id {category_id} does not exist")
    return product_repo.list_products(db, search=search, category_id=category_id, offset=offset, limit=limit)


def get_product_or_404(db: Session, product_id: int) -> Product:
    product = product_repo.get_product(db, product_id)
    if product is None:
        raise NotFoundError(f"Product {product_id} not found")
    return product
