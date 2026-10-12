import enum
from datetime import date as date_
from datetime import datetime

from sqlalchemy import Boolean, Date, DateTime, Enum, Integer, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class IngestionStatus(str, enum.Enum):
    running = "running"
    succeeded = "succeeded"
    partial = "partial"
    failed = "failed"


class AgriIngestionRun(Base):
    """One execution of the Karnataka mandi-data ingestion crawl. Exists so
    ingestion health, freshness, and failures are auditable from the
    database rather than only from logs. A run is never marked `succeeded`
    if any market failed or any request ultimately failed after retries —
    see agri_ingestion_service for the exact status rule."""

    __tablename__ = "agri_ingestion_runs"

    id: Mapped[int] = mapped_column(primary_key=True)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    status: Mapped[IngestionStatus] = mapped_column(
        Enum(IngestionStatus, name="agri_ingestion_status"),
        nullable=False,
        default=IngestionStatus.running,
    )

    records_fetched: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    records_inserted: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    records_updated: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    records_skipped: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    anomalous_records: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    failed_requests: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    markets_attempted: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    markets_failed: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    # Phase 6C: finer-grained accounting, derived from actual request/DB
    # outcomes rather than inferred from the coarser counters above (which
    # stay in place, unused by new code, so nothing existing breaks).
    markets_discovered: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    markets_completed: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    markets_partial: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    markets_skipped_budget: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    unique_records_fetched: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    records_unchanged: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    records_rejected: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    failed_requests_timeout: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    failed_requests_5xx: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    failed_requests_429: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    failed_requests_other: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    full_coverage_achieved: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    remaining_incomplete_work: Mapped[str | None] = mapped_column(Text, nullable=True)

    source_latest_observation_date: Mapped[date_ | None] = mapped_column(Date, nullable=True)
    error_summary: Mapped[str | None] = mapped_column(Text, nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
