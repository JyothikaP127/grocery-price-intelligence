from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class AgriMarket(Base):
    """A Karnataka APMC/mandi market. Upstream market names were verified
    (Phase 5B) to be unique within Karnataka, so name alone is the natural
    key here rather than (name, district) — avoids nullable-FK uniqueness
    edge cases since a market's district is not always resolvable."""

    __tablename__ = "agri_markets"

    id: Mapped[int] = mapped_column(primary_key=True)
    district_id: Mapped[int | None] = mapped_column(
        ForeignKey("agri_districts.id"), nullable=True, index=True
    )
    name: Mapped[str] = mapped_column(String(150), nullable=False, unique=True)
    state: Mapped[str] = mapped_column(String(100), nullable=False, default="Karnataka")
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    district: Mapped["AgriDistrict | None"] = relationship()
