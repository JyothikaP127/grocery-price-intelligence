from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.basket import BasketCompareOut, EstimateOut
from app.schemas.shopping_list import (
    AddItemRequest,
    CreateShoppingListRequest,
    ShoppingListDetailOut,
    ShoppingListItemOut,
    ShoppingListOut,
    UpdateItemRequest,
    UpdateShoppingListRequest,
)
from app.services import basket_service, shopping_list_service

router = APIRouter(prefix="/shopping-lists", tags=["shopping-lists"])


@router.get("", response_model=list[ShoppingListOut])
def list_shopping_lists(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return shopping_list_service.list_shopping_lists(db, user_id=current_user.id)


@router.post("", response_model=ShoppingListDetailOut, status_code=status.HTTP_201_CREATED)
def create_shopping_list(
    payload: CreateShoppingListRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return shopping_list_service.create_shopping_list(db, user_id=current_user.id, name=payload.name)


@router.get("/{list_id}", response_model=ShoppingListDetailOut)
def get_shopping_list(
    list_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    return shopping_list_service.get_shopping_list_detail(db, user_id=current_user.id, list_id=list_id)


@router.patch("/{list_id}", response_model=ShoppingListDetailOut)
def rename_shopping_list(
    list_id: int,
    payload: UpdateShoppingListRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return shopping_list_service.rename_shopping_list(db, user_id=current_user.id, list_id=list_id, name=payload.name)


@router.delete("/{list_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_shopping_list(
    list_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    shopping_list_service.delete_shopping_list(db, user_id=current_user.id, list_id=list_id)
    return None


@router.post("/{list_id}/items", response_model=ShoppingListItemOut, status_code=status.HTTP_201_CREATED)
def add_item(
    list_id: int,
    payload: AddItemRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return shopping_list_service.add_item(
        db, user_id=current_user.id, list_id=list_id, product_id=payload.product_id, quantity=payload.quantity
    )


@router.patch("/{list_id}/items/{item_id}", response_model=ShoppingListItemOut)
def update_item(
    list_id: int,
    item_id: int,
    payload: UpdateItemRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return shopping_list_service.update_item_quantity(
        db, user_id=current_user.id, list_id=list_id, item_id=item_id, quantity=payload.quantity
    )


@router.delete("/{list_id}/items/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_item(
    list_id: int,
    item_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    shopping_list_service.delete_item(db, user_id=current_user.id, list_id=list_id, item_id=item_id)
    return None


@router.get("/{list_id}/estimate", response_model=EstimateOut)
def estimate_shopping_list(
    list_id: int,
    area_id: int = Query(...),
    source_id: int | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    shopping_list = shopping_list_service.get_shopping_list_detail(db, user_id=current_user.id, list_id=list_id)
    return basket_service.estimate(db, shopping_list=shopping_list, area_id=area_id, source_id=source_id)


@router.get("/{list_id}/compare", response_model=BasketCompareOut)
def compare_shopping_list(
    list_id: int,
    area_id: int = Query(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    shopping_list = shopping_list_service.get_shopping_list_detail(db, user_id=current_user.id, list_id=list_id)
    return basket_service.compare(db, shopping_list=shopping_list, area_id=area_id)
