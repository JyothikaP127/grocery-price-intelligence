from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload, selectinload

from app.models.shopping_list import ShoppingList, ShoppingListItem


def list_for_user(db: Session, user_id: int) -> list[ShoppingList]:
    stmt = (
        select(ShoppingList)
        .options(selectinload(ShoppingList.items))
        .where(ShoppingList.user_id == user_id)
        .order_by(ShoppingList.updated_at.desc())
    )
    return list(db.execute(stmt).scalars().all())


def get_owned(db: Session, *, list_id: int, user_id: int) -> ShoppingList | None:
    """Scoped by user_id in the query itself, not checked after the fact —
    a cross-user lookup simply doesn't match any row."""
    stmt = (
        select(ShoppingList)
        .options(selectinload(ShoppingList.items).joinedload(ShoppingListItem.product))
        .where(ShoppingList.id == list_id, ShoppingList.user_id == user_id)
    )
    return db.execute(stmt).scalar_one_or_none()


def create(db: Session, *, user_id: int, name: str) -> ShoppingList:
    shopping_list = ShoppingList(user_id=user_id, name=name)
    db.add(shopping_list)
    db.commit()
    db.refresh(shopping_list)
    return shopping_list


def update_name(db: Session, shopping_list: ShoppingList, name: str) -> ShoppingList:
    shopping_list.name = name
    db.commit()
    db.refresh(shopping_list)
    return shopping_list


def delete(db: Session, shopping_list: ShoppingList) -> None:
    db.delete(shopping_list)
    db.commit()


def get_item_by_product(db: Session, *, shopping_list_id: int, product_id: int) -> ShoppingListItem | None:
    stmt = select(ShoppingListItem).where(
        ShoppingListItem.shopping_list_id == shopping_list_id, ShoppingListItem.product_id == product_id
    )
    return db.execute(stmt).scalar_one_or_none()


def get_item_in_list(db: Session, *, shopping_list_id: int, item_id: int) -> ShoppingListItem | None:
    stmt = (
        select(ShoppingListItem)
        .options(joinedload(ShoppingListItem.product))
        .where(ShoppingListItem.id == item_id, ShoppingListItem.shopping_list_id == shopping_list_id)
    )
    return db.execute(stmt).scalar_one_or_none()


def add_item(db: Session, *, shopping_list_id: int, product_id: int, quantity) -> ShoppingListItem:
    item = ShoppingListItem(shopping_list_id=shopping_list_id, product_id=product_id, quantity=quantity)
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


def update_item_quantity(db: Session, item: ShoppingListItem, quantity) -> ShoppingListItem:
    item.quantity = quantity
    db.commit()
    db.refresh(item)
    return item


def delete_item(db: Session, item: ShoppingListItem) -> None:
    db.delete(item)
    db.commit()
