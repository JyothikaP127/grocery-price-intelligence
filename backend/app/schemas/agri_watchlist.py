from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.models.agri_watchlist_item import WatchType
from app.schemas.agri_catalog import CommodityRef, MarketRef


class WatchlistItemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    watch_type: WatchType
    commodity: CommodityRef | None
    market: MarketRef | None
    created_at: datetime


class WatchlistCreateRequest(BaseModel):
    watch_type: WatchType
    commodity_id: int | None = None
    market_id: int | None = None
