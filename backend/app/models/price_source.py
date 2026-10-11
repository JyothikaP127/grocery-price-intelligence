import enum
from datetime import datetime

from sqlalchemy import Boolean, DateTime, Enum, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class SourceType(str, enum.Enum):
    online_retailer = "online_retailer"
    supermarket_chain = "supermarket_chain"
    grocery_platform = "grocery_platform"
    manual_curated = "manual_curated"
    api_integration = "api_integration"


class PriceSource(Base):
    """A source of price data: an online retailer, platform, chain, manually
    curated entry, or (later) an API integration. Not assumed to be a
    physical branch with an address."""

    __tablename__ = "price_sources"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(150), nullable=False, unique=True)
    source_type: Mapped[SourceType] = mapped_column(Enum(SourceType, name="source_type"), nullable=False)
    website_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    description: Mapped[str | None] = mapped_column(String(500), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    prices: Mapped[list["Price"]] = relationship(back_populates="source")
