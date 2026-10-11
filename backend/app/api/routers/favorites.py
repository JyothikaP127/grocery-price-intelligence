from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.favorite import FavoriteCheckOut, FavoriteOut
from app.services import favorite_service

router = APIRouter(prefix="/favorites", tags=["favorites"])


@router.get("", response_model=list[FavoriteOut])
def list_favorites(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return favorite_service.list_favorites(db, user_id=current_user.id)


@router.post("/{product_id}", response_model=FavoriteOut, status_code=status.HTTP_201_CREATED)
def add_favorite(
    product_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    return favorite_service.add_favorite(db, user_id=current_user.id, product_id=product_id)


@router.delete("/{product_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_favorite(
    product_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    favorite_service.remove_favorite(db, user_id=current_user.id, product_id=product_id)
    return None


@router.get("/{product_id}/check", response_model=FavoriteCheckOut)
def check_favorite(
    product_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    return FavoriteCheckOut(
        product_id=product_id, is_favorite=favorite_service.is_favorite(db, user_id=current_user.id, product_id=product_id)
    )
