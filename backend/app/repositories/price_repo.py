from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.price import Price


def list_prices(
    db: Session,
    *,
    product_id: int | None = None,
    area_id: int | None = None,
    source_id: int | None = None,
    offset: int = 0,
    limit: int = 100,
) -> list[Price]:
    stmt = select(Price).order_by(Price.recorded_at.desc())
    if product_id is not None:
        stmt = stmt.where(Price.product_id == product_id)
    if area_id is not None:
        stmt = stmt.where(Price.area_id == area_id)
    if source_id is not None:
        stmt = stmt.where(Price.source_id == source_id)
    stmt = stmt.offset(offset).limit(limit)
    return list(db.execute(stmt).scalars().all())


def latest_prices_for_product_in_area(db: Session, *, product_id: int, area_id: int) -> list[Price]:
    """One row per source: the most recent price for (product, area, source)."""
    latest_per_source = (
        select(
            Price.source_id,
            func.max(Price.recorded_at).label("max_recorded_at"),
        )
        .where(Price.product_id == product_id, Price.area_id == area_id)
        .group_by(Price.source_id)
        .subquery()
    )

    stmt = select(Price).join(
        latest_per_source,
        (Price.source_id == latest_per_source.c.source_id)
        & (Price.recorded_at == latest_per_source.c.max_recorded_at),
    ).where(Price.product_id == product_id, Price.area_id == area_id)

    return list(db.execute(stmt).scalars().all())


def price_history(
    db: Session,
    *,
    product_id: int,
    area_id: int | None = None,
    source_id: int | None = None,
) -> list[Price]:
    stmt = select(Price).where(Price.product_id == product_id).order_by(Price.recorded_at.asc())
    if area_id is not None:
        stmt = stmt.where(Price.area_id == area_id)
    if source_id is not None:
        stmt = stmt.where(Price.source_id == source_id)
    return list(db.execute(stmt).scalars().all())
