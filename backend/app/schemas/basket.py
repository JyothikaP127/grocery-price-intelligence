from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel


class EstimateLineOut(BaseModel):
    item_id: int
    product_id: int
    product_name: str
    quantity: Decimal
    unit: str
    is_available: bool
    source_id: int | None
    source_name: str | None
    unit_price: Decimal | None
    subtotal: Decimal | None
    recorded_at: datetime | None
    is_demo_data: bool


class EstimateOut(BaseModel):
    """'Estimated Total' — never implied to be a real-world current price,
    always derived from the project's curated/synthetic price records."""

    list_id: int
    area_id: int
    source_id: int | None
    lines: list[EstimateLineOut]
    estimated_total: Decimal | None
    currency: str
    unavailable_item_count: int


class SourceCoverageLineOut(BaseModel):
    item_id: int
    product_id: int
    product_name: str
    quantity: Decimal
    is_available: bool
    unit_price: Decimal | None
    subtotal: Decimal | None


class SourceCoverageOut(BaseModel):
    source_id: int
    source_name: str
    lines: list[SourceCoverageLineOut]
    items_covered: int
    items_total: int
    total: Decimal | None
    currency: str


class CheapestPerItemLineOut(BaseModel):
    item_id: int
    product_id: int
    product_name: str
    quantity: Decimal
    is_available: bool
    source_id: int | None
    source_name: str | None
    unit_price: Decimal | None
    subtotal: Decimal | None


class CheapestPerItemOut(BaseModel):
    """'Cheapest Among Available Demo Prices' — a deterministic per-item
    minimum across this project's curated price records, not a claim about
    real-world retail prices."""

    lines: list[CheapestPerItemLineOut]
    mixed_total: Decimal | None
    currency: str
    distinct_sources_used: int
    unavailable_item_count: int


class BasketCompareOut(BaseModel):
    list_id: int
    area_id: int
    by_source: list[SourceCoverageOut]
    cheapest_per_item: CheapestPerItemOut
