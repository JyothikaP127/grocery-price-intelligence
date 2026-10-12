from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict

from app.schemas.agri_catalog import CommodityRef, DistrictRef, MarketRef


class ObservationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    market: MarketRef
    district: DistrictRef | None
    commodity: CommodityRef
    variety: str
    grade: str
    arrival_date: date
    min_price: Decimal | None
    max_price: Decimal | None
    modal_price: Decimal | None
    is_anomalous: bool
    anomaly_reason: str | None
    source_name: str
    retrieved_at: datetime


class LatestPricesOut(BaseModel):
    observations: list[ObservationOut]
    total: int
    limit: int
    offset: int


class HistoryPoint(BaseModel):
    arrival_date: date
    min_price: Decimal | None
    max_price: Decimal | None
    modal_price: Decimal | None
    is_anomalous: bool | None  # null for state_average points — an aggregate has no single anomaly flag
    data_points: int | None = None  # only set for state_average points


class HistoryOut(BaseModel):
    mode: str  # "market_specific" | "state_average"
    commodity: CommodityRef
    market: MarketRef | None
    series: list[HistoryPoint]


class MarketCompareEntry(BaseModel):
    market: MarketRef
    variety: str
    grade: str
    modal_price: Decimal | None
    is_anomalous: bool


class MarketCompareOut(BaseModel):
    commodity: CommodityRef
    arrival_date: date | None  # null if this commodity has no observations at all yet
    markets: list[MarketCompareEntry]


class CommodityCompareEntry(BaseModel):
    commodity: CommodityRef
    variety: str
    grade: str
    modal_price: Decimal | None
    is_anomalous: bool


class CommodityCompareOut(BaseModel):
    market: MarketRef
    arrival_date: date | None  # null if this market has no observations at all yet
    commodities: list[CommodityCompareEntry]
