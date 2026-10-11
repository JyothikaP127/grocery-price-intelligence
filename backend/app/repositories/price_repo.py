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
    """One row per source: the most recent NOT-future-dated price for
    (product, area, source)."""
    return latest_prices_for_products_in_area(db, product_ids=[product_id], area_id=area_id)


def latest_prices_for_products_in_area(db: Session, *, product_ids: list[int], area_id: int) -> list[Price]:
    """Batched version: exactly one row per (product, source) — the most
    recent price that is not dated in the future, for every product_id
    requested, in a single query. Used by the single-product compare
    endpoint (with one id) and the shopping-list estimate/compare endpoints
    (with many), so a basket of N items costs one query, not N.

    Ties on recorded_at (two rows for the same product+source stamped at
    the exact same instant — possible once admin/user-submitted prices
    exist) are broken deterministically by the higher id (the row inserted
    last), via ROW_NUMBER() rather than a plain MAX()+join, which could
    return more than one row per group on a genuine tie."""
    if not product_ids:
        return []

    base_filter = (Price.area_id == area_id) & (Price.product_id.in_(product_ids)) & (Price.recorded_at <= func.now())

    ranked = (
        select(
            Price.id,
            func.row_number()
            .over(partition_by=(Price.product_id, Price.source_id), order_by=(Price.recorded_at.desc(), Price.id.desc()))
            .label("rn"),
        )
        .where(base_filter)
        .subquery()
    )

    latest_ids = select(ranked.c.id).where(ranked.c.rn == 1)

    stmt = select(Price).where(Price.id.in_(latest_ids))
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
