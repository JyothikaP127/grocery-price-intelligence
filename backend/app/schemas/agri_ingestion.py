from datetime import date, datetime

from pydantic import BaseModel, ConfigDict

from app.models.agri_ingestion_run import IngestionStatus


class IngestionRunOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    started_at: datetime
    completed_at: datetime | None
    status: IngestionStatus

    # Legacy/coarse counters (Phase 6B)
    records_fetched: int
    records_inserted: int
    records_updated: int
    records_skipped: int
    anomalous_records: int
    failed_requests: int
    markets_attempted: int
    markets_failed: int

    # Phase 6C: granular, request/DB-outcome-derived accounting
    markets_discovered: int
    markets_completed: int
    markets_partial: int
    markets_skipped_budget: int
    unique_records_fetched: int
    records_unchanged: int
    records_rejected: int
    failed_requests_timeout: int
    failed_requests_5xx: int
    failed_requests_429: int
    failed_requests_other: int
    full_coverage_achieved: bool
    remaining_incomplete_work: str | None

    source_latest_observation_date: date | None
    error_summary: str | None
