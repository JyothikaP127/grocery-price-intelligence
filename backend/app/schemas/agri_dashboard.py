from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel

IngestionState = Literal["not_initialized", "running", "succeeded", "partial", "failed"]


class DashboardSummaryOut(BaseModel):
    total_observations: int
    districts_covered: int
    markets_with_data: int
    commodities_tracked: int
    anomalous_observations: int
    latest_observation_date: date | None
    earliest_observation_date: date | None
    full_coverage_achieved: bool
    known_markets_total: int
    markets_completed: int
    ingestion_state: IngestionState
    last_ingestion_started_at: datetime | None
    last_ingestion_completed_at: datetime | None
    last_ingestion_error: str | None
    rate_limited_during_last_run: bool


class FreshnessOut(BaseModel):
    latest_observation_date: date | None
    last_ingestion_completed_at: datetime | None
    days_since_latest_observation: int | None
    source_name: str
    is_stale: bool
