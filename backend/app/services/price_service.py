from sqlalchemy.orm import Session

from app.models.price import DataSourceType, Price
from app.repositories import area_repo, price_repo, price_source_repo, product_repo
from app.schemas.price import PriceComparisonEntry, PriceComparisonOut
from app.services.exceptions import NotFoundError, ValidationError


def _validate_refs(
    db: Session,
    *,
    product_id: int | None = None,
    area_id: int | None = None,
    source_id: int | None = None,
) -> None:
    if product_id is not None and product_repo.get_product(db, product_id) is None:
        raise NotFoundError(f"Product {product_id} not found")
    if area_id is not None and area_repo.get_area(db, area_id) is None:
        raise NotFoundError(f"Area {area_id} not found")
    if source_id is not None and price_source_repo.get_price_source(db, source_id) is None:
        raise NotFoundError(f"Price source {source_id} not found")


def list_prices(
    db: Session,
    *,
    product_id: int | None = None,
    area_id: int | None = None,
    source_id: int | None = None,
    offset: int = 0,
    limit: int = 100,
) -> list[Price]:
    _validate_refs(db, product_id=product_id, area_id=area_id, source_id=source_id)
    return price_repo.list_prices(
        db, product_id=product_id, area_id=area_id, source_id=source_id, offset=offset, limit=limit
    )


def compare_prices(db: Session, *, product_id: int, area_id: int) -> PriceComparisonOut:
    """Show all available prices for `product_id` in `area_id`, one row per
    price source (the most recent observation for each), sorted cheapest
    first, with the lowest flagged."""
    _validate_refs(db, product_id=product_id, area_id=area_id)

    rows = price_repo.latest_prices_for_product_in_area(db, product_id=product_id, area_id=area_id)
    available = [r for r in rows if r.is_available]
    available.sort(key=lambda r: r.price)

    lowest_price = available[0].price if available else None
    entries = [
        PriceComparisonEntry(
            source_id=row.source_id,
            source_name=row.source.name,
            price=row.price,
            currency=row.currency,
            recorded_at=row.recorded_at,
            is_lowest=(row.price == lowest_price),
            is_demo_data=(row.data_source_type == DataSourceType.seed_synthetic),
        )
        for row in available
    ]

    return PriceComparisonOut(
        product_id=product_id,
        area_id=area_id,
        entries=entries,
        lowest_price=lowest_price,
    )


def price_history(
    db: Session, *, product_id: int, area_id: int | None = None, source_id: int | None = None
) -> list[Price]:
    _validate_refs(db, product_id=product_id, area_id=area_id, source_id=source_id)
    return price_repo.price_history(db, product_id=product_id, area_id=area_id, source_id=source_id)
