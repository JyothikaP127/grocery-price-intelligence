from datetime import datetime

from sqlalchemy import DateTime, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class AgriDistrict(Base):
    """A Karnataka district, as reported by the upstream Mandi API. Rows are
    created on demand during ingestion, never seeded or hand-entered."""

    __tablename__ = "agri_districts"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False, unique=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
