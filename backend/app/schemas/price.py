from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict

from app.models.price import DataSourceType


class PriceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    product_id: int
    source_id: int
    area_id: int
    price: Decimal
    currency: str
    recorded_at: datetime
    data_source_type: DataSourceType
    is_available: bool


class PriceComparisonEntry(BaseModel):
    source_id: int
    source_name: str
    price: Decimal
    currency: str
    recorded_at: datetime
    is_lowest: bool
    is_demo_data: bool


class PriceComparisonOut(BaseModel):
    product_id: int
    area_id: int
    entries: list[PriceComparisonEntry]
    lowest_price: Decimal | None
