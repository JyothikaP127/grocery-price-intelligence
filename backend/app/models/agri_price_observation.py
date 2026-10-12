from datetime import date as date_
from datetime import datetime
from decimal import Decimal

from sqlalchemy import BigInteger, Boolean, Date, DateTime, ForeignKey, Index, Numeric, String, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class AgriPriceObservation(Base):
    """One upstream mandi price report: a single market reporting a single
    commodity/variety/grade on a single arrival_date. min/max/modal prices
    are stored EXACTLY as received, including anomalous ones (never
    corrected, never dropped) — see is_anomalous/anomaly_reason.

    Deduplication uses a natural key (market, commodity, variety, grade,
    arrival_date), NOT the upstream `id` alone — Phase 5B could not verify
    upstream ids are stable across days, so relying on them alone for
    uniqueness was judged unsafe. variety/grade default to "" (never NULL)
    specifically so the unique constraint below actually enforces
    uniqueness — Postgres treats NULL as distinct from NULL, which would
    silently defeat a uniqueness constraint built on nullable columns."""

    __tablename__ = "agri_price_observations"
    __table_args__ = (
        UniqueConstraint(
            "market_id", "commodity_id", "variety", "grade", "arrival_date",
            name="uq_agri_observation_natural_key",
        ),
        Index("ix_agri_obs_market_commodity_date", "market_id", "commodity_id", "arrival_date"),
        Index("ix_agri_obs_district_date", "district_id", "arrival_date"),
        Index("ix_agri_obs_commodity_date", "commodity_id", "arrival_date"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    market_id: Mapped[int] = mapped_column(ForeignKey("agri_markets.id"), nullable=False, index=True)
    commodity_id: Mapped[int] = mapped_column(ForeignKey("agri_commodities.id"), nullable=False, index=True)
    district_id: Mapped[int | None] = mapped_column(
        ForeignKey("agri_districts.id"), nullable=True, index=True
    )

    variety: Mapped[str] = mapped_column(String(150), nullable=False, default="")
    grade: Mapped[str] = mapped_column(String(100), nullable=False, default="")
    arrival_date: Mapped[date_] = mapped_column(Date, nullable=False, index=True)

    # Nullable, not defaulted to 0 — a genuinely missing upstream price must
    # be stored as missing, not invented as zero.
    min_price: Mapped[Decimal | None] = mapped_column(Numeric(10, 2), nullable=True)
    max_price: Mapped[Decimal | None] = mapped_column(Numeric(10, 2), nullable=True)
    modal_price: Mapped[Decimal | None] = mapped_column(Numeric(10, 2), nullable=True)

    is_anomalous: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    anomaly_reason: Mapped[str | None] = mapped_column(String(255), nullable=True)

    source_name: Mapped[str] = mapped_column(String(50), nullable=False, default="mandi-api")
    upstream_record_id: Mapped[int | None] = mapped_column(BigInteger, nullable=True, index=True)
    retrieved_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    ingestion_run_id: Mapped[int | None] = mapped_column(
        ForeignKey("agri_ingestion_runs.id"), nullable=True, index=True
    )

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    market: Mapped["AgriMarket"] = relationship()
    commodity: Mapped["AgriCommodity"] = relationship()
    district: Mapped["AgriDistrict | None"] = relationship()
