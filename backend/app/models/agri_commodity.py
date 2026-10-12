from datetime import datetime

from sqlalchemy import DateTime, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class AgriCommodity(Base):
    """A commodity name as reported by the upstream Mandi API (e.g. "Onion").
    Varieties and grades are intentionally NOT normalized into their own
    tables — Phase 5B found them commodity-dependent and inconsistently
    named upstream (e.g. "Local" used as both a variety and a grade), so
    they are stored as plain strings directly on the observation row."""

    __tablename__ = "agri_commodities"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(150), nullable=False, unique=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
