import enum
from datetime import datetime

from sqlalchemy import Boolean, DateTime, Enum, ForeignKey, Numeric, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class DataSourceType(str, enum.Enum):
    seed_synthetic = "seed_synthetic"
    admin_manual = "admin_manual"
    user_submission = "user_submission"
    api_integration = "api_integration"


class Price(Base):
    """Append-only price observation. Never updated in place — the "current"
    price for a (product, source, area) triple is the row with the latest
    recorded_at. This same table backs both current-price lookups and
    price-history/trend charts."""

    __tablename__ = "prices"

    id: Mapped[int] = mapped_column(primary_key=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id"), nullable=False, index=True)
    source_id: Mapped[int] = mapped_column(ForeignKey("price_sources.id"), nullable=False, index=True)
    area_id: Mapped[int] = mapped_column(ForeignKey("areas.id"), nullable=False, index=True)

    price: Mapped[float] = mapped_column(Numeric(10, 2), nullable=False)
    currency: Mapped[str] = mapped_column(String(3), nullable=False, default="INR")
    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)

    data_source_type: Mapped[DataSourceType] = mapped_column(
        Enum(DataSourceType, name="data_source_type"),
        nullable=False,
        default=DataSourceType.seed_synthetic,
    )
    # Pointer to an external record once a real integration exists (e.g. an
    # API response id). Always null for seed data.
    source_reference: Mapped[str | None] = mapped_column(String(255), nullable=True)
    is_available: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    product: Mapped["Product"] = relationship(back_populates="prices")
    source: Mapped["PriceSource"] = relationship(back_populates="prices")
    area: Mapped["Area"] = relationship(back_populates="prices")
