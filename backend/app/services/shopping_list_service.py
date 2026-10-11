from decimal import Decimal

from sqlalchemy.orm import Session

from app.models.shopping_list import ShoppingList, ShoppingListItem
from app.repositories import product_repo, shopping_list_repo
from app.schemas.shopping_list import ShoppingListOut
from app.services.exceptions import ConflictError, NotFoundError


def _get_owned_or_404(db: Session, *, list_id: int, user_id: int) -> ShoppingList:
    """Ownership is enforced in the query itself (WHERE user_id = ...), so a
    list that exists but belongs to someone else returns 404 — identical to
    a list that doesn't exist at all. Never reveals the other user's data."""
    shopping_list = shopping_list_repo.get_owned(db, list_id=list_id, user_id=user_id)
    if shopping_list is None:
        raise NotFoundError(f"Shopping list {list_id} not found")
    return shopping_list


def list_shopping_lists(db: Session, *, user_id: int) -> list[ShoppingListOut]:
    lists = shopping_list_repo.list_for_user(db, user_id)
    return [
        ShoppingListOut(
            id=sl.id, name=sl.name, created_at=sl.created_at, updated_at=sl.updated_at, item_count=len(sl.items)
        )
        for sl in lists
    ]


def get_shopping_list_detail(db: Session, *, user_id: int, list_id: int) -> ShoppingList:
    return _get_owned_or_404(db, list_id=list_id, user_id=user_id)


def create_shopping_list(db: Session, *, user_id: int, name: str) -> ShoppingList:
    return shopping_list_repo.create(db, user_id=user_id, name=name)


def rename_shopping_list(db: Session, *, user_id: int, list_id: int, name: str) -> ShoppingList:
    shopping_list = _get_owned_or_404(db, list_id=list_id, user_id=user_id)
    return shopping_list_repo.update_name(db, shopping_list, name)


def delete_shopping_list(db: Session, *, user_id: int, list_id: int) -> None:
    shopping_list = _get_owned_or_404(db, list_id=list_id, user_id=user_id)
    shopping_list_repo.delete(db, shopping_list)


def add_item(db: Session, *, user_id: int, list_id: int, product_id: int, quantity: Decimal) -> ShoppingListItem:
    _get_owned_or_404(db, list_id=list_id, user_id=user_id)  # ownership check before any write

    if product_repo.get_product(db, product_id) is None:
        raise NotFoundError(f"Product {product_id} not found")

    if shopping_list_repo.get_item_by_product(db, shopping_list_id=list_id, product_id=product_id) is not None:
        raise ConflictError(
            "This product is already in the list — update its quantity instead of adding it again."
        )

    return shopping_list_repo.add_item(db, shopping_list_id=list_id, product_id=product_id, quantity=quantity)


def _get_owned_item_or_404(db: Session, *, user_id: int, list_id: int, item_id: int) -> ShoppingListItem:
    _get_owned_or_404(db, list_id=list_id, user_id=user_id)
    item = shopping_list_repo.get_item_in_list(db, shopping_list_id=list_id, item_id=item_id)
    if item is None:
        raise NotFoundError(f"Item {item_id} not found in list {list_id}")
    return item


def update_item_quantity(
    db: Session, *, user_id: int, list_id: int, item_id: int, quantity: Decimal
) -> ShoppingListItem:
    item = _get_owned_item_or_404(db, user_id=user_id, list_id=list_id, item_id=item_id)
    return shopping_list_repo.update_item_quantity(db, item, quantity)


def delete_item(db: Session, *, user_id: int, list_id: int, item_id: int) -> None:
    item = _get_owned_item_or_404(db, user_id=user_id, list_id=list_id, item_id=item_id)
    shopping_list_repo.delete_item(db, item)
