import enum
from datetime import datetime

from sqlalchemy import DateTime, Enum, ForeignKey, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class CrawlStatus(str, enum.Enum):
    pending = "pending"
    completed = "completed"
    partial = "partial"
    failed = "failed"


class AgriMarketCrawlStatus(Base):
    """Per-market crawl checkpoint — what makes ingestion resumable without
    an elaborate job framework. Keyed by the exact upstream market name
    (not a FK to agri_markets, since a market can be checkpointed as
    "pending" before any observation row for it exists).

    Phase 6C root cause: the upstream `market=` filter does SUBSTRING
    matching, not exact matching (confirmed live — querying
    market=Bengaluru APMC also returns rows whose own market field is
    "Binny Mill (FF&V) Bengaluru APMC", because the former is a literal
    substring of the latter). This means a single fetch can yield data for
    a market we never explicitly targeted ("bycatch"), so completeness is
    tracked per the record's own exact market field, not per the name we
    queried with — see agri_ingestion_service for exactly how a market
    earns "completed" vs "partial"."""

    __tablename__ = "agri_market_crawl_status"

    id: Mapped[int] = mapped_column(primary_key=True)
    market_name: Mapped[str] = mapped_column(String(150), nullable=False, unique=True)
    status: Mapped[CrawlStatus] = mapped_column(
        Enum(CrawlStatus, name="agri_crawl_status"), nullable=False, default=CrawlStatus.pending
    )
    last_attempted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_run_id: Mapped[int | None] = mapped_column(ForeignKey("agri_ingestion_runs.id"), nullable=True)
    records_last_seen: Mapped[int | None] = mapped_column(Integer, nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    # Phase 6F: JSON-encoded list of commodity names already fetched during
    # this market's commodity subdivision, so a resumed run continues from
    # where a prior one stopped instead of restarting from the first
    # (alphabetically-sorted) commodity every time.
    subdivided_commodities: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
