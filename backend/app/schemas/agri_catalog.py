from pydantic import BaseModel, ConfigDict

from app.models.agri_market_crawl_status import CrawlStatus


class DistrictOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    market_count: int


class DistrictRef(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str


class MarketOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    district: DistrictRef | None
    crawl_status: CrawlStatus | None


class MarketRef(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str


class CommodityOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    market_count: int


class CommodityRef(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str


class DistrictListOut(BaseModel):
    districts: list[DistrictOut]


class MarketListOut(BaseModel):
    markets: list[MarketOut]


class CommodityListOut(BaseModel):
    commodities: list[CommodityOut]
