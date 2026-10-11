from sqlalchemy.orm import Session

from app.models.category import Category
from app.repositories import category_repo


def list_categories(db: Session) -> list[Category]:
    return category_repo.list_categories(db)
