from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.models.agri_watchlist_item import AgriWatchlistItem, WatchType


def list_for_user(db: Session, user_id: int) -> list[AgriWatchlistItem]:
    stmt = (
        select(AgriWatchlistItem)
        .options(joinedload(AgriWatchlistItem.commodity), joinedload(AgriWatchlistItem.market))
        .where(AgriWatchlistItem.user_id == user_id)
        .order_by(AgriWatchlistItem.created_at.desc())
    )
    return list(db.execute(stmt).unique().scalars().all())


def find(
    db: Session, *, user_id: int, watch_type: WatchType, commodity_id: int | None, market_id: int | None
) -> AgriWatchlistItem | None:
    stmt = select(AgriWatchlistItem).where(
        AgriWatchlistItem.user_id == user_id,
        AgriWatchlistItem.watch_type == watch_type,
        AgriWatchlistItem.commodity_id == commodity_id,
        AgriWatchlistItem.market_id == market_id,
    )
    return db.execute(stmt).scalar_one_or_none()


def get_for_user(db: Session, *, user_id: int, item_id: int) -> AgriWatchlistItem | None:
    stmt = select(AgriWatchlistItem).where(
        AgriWatchlistItem.id == item_id, AgriWatchlistItem.user_id == user_id
    )
    return db.execute(stmt).scalar_one_or_none()


def create(
    db: Session, *, user_id: int, watch_type: WatchType, commodity_id: int | None, market_id: int | None
) -> AgriWatchlistItem:
    item = AgriWatchlistItem(
        user_id=user_id, watch_type=watch_type, commodity_id=commodity_id, market_id=market_id
    )
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


def delete(db: Session, item: AgriWatchlistItem) -> None:
    db.delete(item)
    db.commit()
