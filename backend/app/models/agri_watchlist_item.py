import enum
from datetime import datetime

from sqlalchemy import DateTime, Enum, ForeignKey, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class WatchType(str, enum.Enum):
    commodity = "commodity"
    market = "market"
    commodity_market_pair = "commodity_market_pair"


class AgriWatchlistItem(Base):
    """A user's agricultural watchlist entry — a commodity, a market, or a
    specific commodity+market pair. Deliberately separate from the grocery
    `Favorite` model: the watched entities and their identity rules differ
    (exactly one of commodity_id/market_id depending on watch_type, both
    for a pair), so reusing Favorite would force an awkward shared shape.

    The unique constraint below is a defensive secondary safeguard, not the
    primary duplicate-prevention mechanism — Postgres treats NULL as
    distinct from NULL, so two 'commodity'-only watches (market_id always
    NULL) for the same commodity would NOT violate it. The service layer
    checks for an existing identical row before inserting (same idiom as
    favorite_service.add_favorite)."""

    __tablename__ = "agri_watchlist_items"
    __table_args__ = (
        UniqueConstraint(
            "user_id", "watch_type", "commodity_id", "market_id", name="uq_agri_watchlist_item"
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)
    watch_type: Mapped[WatchType] = mapped_column(Enum(WatchType, name="agri_watch_type"), nullable=False)
    commodity_id: Mapped[int | None] = mapped_column(ForeignKey("agri_commodities.id"), nullable=True)
    market_id: Mapped[int | None] = mapped_column(ForeignKey("agri_markets.id"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    commodity: Mapped["AgriCommodity | None"] = relationship()
    market: Mapped["AgriMarket | None"] = relationship()
