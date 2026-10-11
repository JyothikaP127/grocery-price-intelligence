"""Shopping-list price estimation and cross-source basket comparison.

All calculation lives here, not in route handlers. Nothing here invents a
price: every number traces back to a real `prices` row that is the latest
available, non-future-dated observation for that (product, source, area) —
see app/repositories/price_repo.py. The dataset behind these numbers is
curated/synthetic demo data (see docs/ARCHITECTURE.md §0); this module's
job is arithmetic over that data, not a claim about real markets.
"""
from decimal import Decimal

from sqlalchemy.orm import Session

from app.models.price import DataSourceType, Price
from app.models.shopping_list import ShoppingList, ShoppingListItem
from app.repositories import area_repo, price_repo, price_source_repo
from app.schemas.basket import (
    BasketCompareOut,
    CheapestPerItemLineOut,
    CheapestPerItemOut,
    EstimateLineOut,
    EstimateOut,
    SourceCoverageLineOut,
    SourceCoverageOut,
)
from app.services.exceptions import NotFoundError, ValidationError


def _latest_available_prices_by_product_and_source(
    db: Session, *, items: list[ShoppingListItem], area_id: int
) -> dict[int, dict[int, Price]]:
    """{product_id: {source_id: Price}} — only the latest, available,
    not-future-dated observation per (product, source) in this area."""
    product_ids = [item.product_id for item in items]
    rows = price_repo.latest_prices_for_products_in_area(db, product_ids=product_ids, area_id=area_id)

    by_product: dict[int, dict[int, Price]] = {}
    for row in rows:
        if not row.is_available:
            continue
        by_product.setdefault(row.product_id, {})[row.source_id] = row
    return by_product


def _require_area(db: Session, area_id: int) -> None:
    if area_repo.get_area(db, area_id) is None:
        raise NotFoundError(f"Area {area_id} not found")


def estimate(
    db: Session, *, shopping_list: ShoppingList, area_id: int, source_id: int | None
) -> EstimateOut:
    _require_area(db, area_id)
    if source_id is not None and price_source_repo.get_price_source(db, source_id) is None:
        raise NotFoundError(f"Price source {source_id} not found")

    items = shopping_list.items
    prices_by_product = _latest_available_prices_by_product_and_source(db, items=items, area_id=area_id)

    lines: list[EstimateLineOut] = []
    total = Decimal("0")
    unavailable_count = 0
    currency = "INR"

    for item in items:
        sources_for_product = prices_by_product.get(item.product_id, {})

        chosen: Price | None = None
        if source_id is not None:
            chosen = sources_for_product.get(source_id)
        elif sources_for_product:
            chosen = min(sources_for_product.values(), key=lambda p: p.price)

        if chosen is None:
            unavailable_count += 1
            lines.append(
                EstimateLineOut(
                    item_id=item.id,
                    product_id=item.product_id,
                    product_name=item.product.name,
                    quantity=item.quantity,
                    unit=item.product.unit,
                    is_available=False,
                    source_id=None,
                    source_name=None,
                    unit_price=None,
                    subtotal=None,
                    recorded_at=None,
                    is_demo_data=True,
                )
            )
            continue

        subtotal = (chosen.price * item.quantity).quantize(Decimal("0.01"))
        total += subtotal
        currency = chosen.currency
        lines.append(
            EstimateLineOut(
                item_id=item.id,
                product_id=item.product_id,
                product_name=item.product.name,
                quantity=item.quantity,
                unit=item.product.unit,
                is_available=True,
                source_id=chosen.source_id,
                source_name=chosen.source.name,
                unit_price=chosen.price,
                subtotal=subtotal,
                recorded_at=chosen.recorded_at,
                is_demo_data=(chosen.data_source_type == DataSourceType.seed_synthetic),
            )
        )

    return EstimateOut(
        list_id=shopping_list.id,
        area_id=area_id,
        source_id=source_id,
        lines=lines,
        estimated_total=total if any(line.is_available for line in lines) else None,
        currency=currency,
        unavailable_item_count=unavailable_count,
    )


def compare(db: Session, *, shopping_list: ShoppingList, area_id: int) -> BasketCompareOut:
    _require_area(db, area_id)

    items = shopping_list.items
    if not items:
        raise ValidationError("This shopping list has no items to compare.")

    prices_by_product = _latest_available_prices_by_product_and_source(db, items=items, area_id=area_id)
    all_sources = price_source_repo.list_price_sources(db)

    by_source: list[SourceCoverageOut] = []
    for source in all_sources:
        lines: list[SourceCoverageLineOut] = []
        covered = 0
        source_total = Decimal("0")
        currency = "INR"

        for item in items:
            price_row = prices_by_product.get(item.product_id, {}).get(source.id)
            if price_row is None:
                lines.append(
                    SourceCoverageLineOut(
                        item_id=item.id,
                        product_id=item.product_id,
                        product_name=item.product.name,
                        quantity=item.quantity,
                        is_available=False,
                        unit_price=None,
                        subtotal=None,
                    )
                )
                continue

            subtotal = (price_row.price * item.quantity).quantize(Decimal("0.01"))
            covered += 1
            source_total += subtotal
            currency = price_row.currency
            lines.append(
                SourceCoverageLineOut(
                    item_id=item.id,
                    product_id=item.product_id,
                    product_name=item.product.name,
                    quantity=item.quantity,
                    is_available=True,
                    unit_price=price_row.price,
                    subtotal=subtotal,
                )
            )

        by_source.append(
            SourceCoverageOut(
                source_id=source.id,
                source_name=source.name,
                lines=lines,
                items_covered=covered,
                items_total=len(items),
                total=source_total if covered > 0 else None,
                currency=currency,
            )
        )

    cheapest_lines: list[CheapestPerItemLineOut] = []
    mixed_total = Decimal("0")
    sources_used: set[int] = set()
    unavailable_count = 0
    cheapest_currency = "INR"

    for item in items:
        candidates = prices_by_product.get(item.product_id, {})
        if not candidates:
            unavailable_count += 1
            cheapest_lines.append(
                CheapestPerItemLineOut(
                    item_id=item.id,
                    product_id=item.product_id,
                    product_name=item.product.name,
                    quantity=item.quantity,
                    is_available=False,
                    source_id=None,
                    source_name=None,
                    unit_price=None,
                    subtotal=None,
                )
            )
            continue

        best = min(candidates.values(), key=lambda p: p.price)
        subtotal = (best.price * item.quantity).quantize(Decimal("0.01"))
        mixed_total += subtotal
        sources_used.add(best.source_id)
        cheapest_currency = best.currency
        cheapest_lines.append(
            CheapestPerItemLineOut(
                item_id=item.id,
                product_id=item.product_id,
                product_name=item.product.name,
                quantity=item.quantity,
                is_available=True,
                source_id=best.source_id,
                source_name=best.source.name,
                unit_price=best.price,
                subtotal=subtotal,
            )
        )

    cheapest_per_item = CheapestPerItemOut(
        lines=cheapest_lines,
        mixed_total=mixed_total if sources_used else None,
        currency=cheapest_currency,
        distinct_sources_used=len(sources_used),
        unavailable_item_count=unavailable_count,
    )

    return BasketCompareOut(
        list_id=shopping_list.id, area_id=area_id, by_source=by_source, cheapest_per_item=cheapest_per_item
    )
