from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.agri_watchlist import WatchlistCreateRequest, WatchlistItemOut
from app.services import agri_watchlist_service

router = APIRouter(prefix="/agri/watchlist", tags=["agri-watchlist"])


@router.get("", response_model=list[WatchlistItemOut])
def list_watchlist(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return agri_watchlist_service.list_watchlist(db, user_id=current_user.id)


@router.post("", response_model=WatchlistItemOut, status_code=status.HTTP_201_CREATED)
def add_watchlist_item(
    payload: WatchlistCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return agri_watchlist_service.add_watchlist_item(
        db,
        user_id=current_user.id,
        watch_type=payload.watch_type,
        commodity_id=payload.commodity_id,
        market_id=payload.market_id,
    )


@router.delete("/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_watchlist_item(
    item_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    agri_watchlist_service.remove_watchlist_item(db, user_id=current_user.id, item_id=item_id)
    return None
