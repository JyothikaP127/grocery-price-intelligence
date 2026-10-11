from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, Numeric, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class Product(Base):
    __tablename__ = "products"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
    category_id: Mapped[int] = mapped_column(ForeignKey("categories.id"), nullable=False)
    brand: Mapped[str | None] = mapped_column(String(100), nullable=True)

    # Package identity: "Rice 1kg" and "Rice 5kg" are different rows because
    # their prices cannot be directly compared without this.
    quantity: Mapped[float] = mapped_column(Numeric(10, 3), nullable=False)
    unit: Mapped[str] = mapped_column(String(20), nullable=False)  # e.g. 'kg', 'g', 'litre', 'ml', 'dozen', 'pack'

    # Normalized to a base weight/volume unit (grams or ml) so price-per-kg
    # / price-per-litre can be computed without re-parsing `unit`. Null when
    # the unit isn't weight/volume-based (e.g. 'dozen', 'pack').
    normalized_quantity: Mapped[float | None] = mapped_column(Numeric(10, 3), nullable=True)
    normalized_unit: Mapped[str | None] = mapped_column(String(10), nullable=True)  # 'g' or 'ml'

    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    description: Mapped[str | None] = mapped_column(String(500), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    category: Mapped["Category"] = relationship(back_populates="products")
    prices: Mapped[list["Price"]] = relationship(back_populates="product")
