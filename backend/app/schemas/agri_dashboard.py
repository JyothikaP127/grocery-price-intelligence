from datetime import date, datetime

from pydantic import BaseModel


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


class FreshnessOut(BaseModel):
    latest_observation_date: date | None
    last_ingestion_completed_at: datetime | None
    days_since_latest_observation: int | None
    source_name: str
    is_stale: bool
