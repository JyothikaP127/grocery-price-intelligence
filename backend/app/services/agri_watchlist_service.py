from sqlalchemy.orm import Session

from app.models.agri_watchlist_item import AgriWatchlistItem, WatchType
from app.repositories import agri_query_repo, agri_watchlist_repo
from app.services.exceptions import NotFoundError, ValidationError


def list_watchlist(db: Session, *, user_id: int) -> list[AgriWatchlistItem]:
    return agri_watchlist_repo.list_for_user(db, user_id)


def _validate_shape(watch_type: WatchType, commodity_id: int | None, market_id: int | None) -> None:
    if watch_type == WatchType.commodity:
        if commodity_id is None or market_id is not None:
            raise ValidationError("watch_type 'commodity' requires commodity_id and no market_id")
    elif watch_type == WatchType.market:
        if market_id is None or commodity_id is not None:
            raise ValidationError("watch_type 'market' requires market_id and no commodity_id")
    elif watch_type == WatchType.commodity_market_pair:
        if commodity_id is None or market_id is None:
            raise ValidationError("watch_type 'commodity_market_pair' requires both commodity_id and market_id")


def add_watchlist_item(
    db: Session, *, user_id: int, watch_type: WatchType, commodity_id: int | None, market_id: int | None
) -> AgriWatchlistItem:
    _validate_shape(watch_type, commodity_id, market_id)

    if commodity_id is not None and agri_query_repo.get_commodity_by_id(db, commodity_id) is None:
        raise NotFoundError(f"Commodity {commodity_id} not found")
    if market_id is not None and agri_query_repo.get_market_by_id(db, market_id) is None:
        raise NotFoundError(f"Market {market_id} not found")

    existing = agri_watchlist_repo.find(
        db, user_id=user_id, watch_type=watch_type, commodity_id=commodity_id, market_id=market_id
    )
    if existing is not None:
        return existing  # idempotent, same idiom as favorite_service.add_favorite
    return agri_watchlist_repo.create(
        db, user_id=user_id, watch_type=watch_type, commodity_id=commodity_id, market_id=market_id
    )


def remove_watchlist_item(db: Session, *, user_id: int, item_id: int) -> None:
    item = agri_watchlist_repo.get_for_user(db, user_id=user_id, item_id=item_id)
    if item is None:
        raise NotFoundError(f"Watchlist item {item_id} not found")
    agri_watchlist_repo.delete(db, item)
