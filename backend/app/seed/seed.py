"""Deterministic seed logic for the Grocery Price Intelligence Platform.

Run via `python -m app.seed` (see app/seed/__main__.py). Safe to re-run:
without --reset it refuses to touch a database that already has seed data;
with --reset it wipes seed-managed tables first, so re-seeding is
reproducible from an empty database.
"""
import random
from datetime import datetime, timedelta, timezone

from sqlalchemy import delete, insert, select
from sqlalchemy.orm import Session

from app.db.session import SessionLocal
from app.models.area import Area
from app.models.category import Category
from app.models.favorite import Favorite
from app.models.price import Price
from app.models.price_source import PriceSource
from app.models.price_submission import PriceSubmission
from app.models.product import Product
from app.models.shopping_list import ShoppingList, ShoppingListItem
from app.seed.data import (
    AREAS,
    CATEGORIES,
    PRICE_SOURCES,
    PRODUCT_CATALOG,
    SOURCE_CATEGORY_COVERAGE,
    SOURCE_PRICE_MULTIPLIER,
    normalize,
)

RNG_SEED = 42
HISTORY_POINTS = 8
WEEKS_BETWEEN_POINTS = 2
PRODUCT_INCLUSION_PROBABILITY = 0.85
MIN_AREA_COVERAGE_FRACTION = 0.6


def _wipe_seed_tables(db: Session) -> None:
    """Delete seed-managed data, in FK-safe order. favorites/shopping_lists
    are user-generated and would normally be left alone, but Phase 1 has no
    users yet, so clearing them here too keeps --reset fully reproducible."""
    db.execute(delete(Favorite))
    db.execute(delete(ShoppingListItem))
    db.execute(delete(ShoppingList))
    db.execute(delete(PriceSubmission))
    db.execute(delete(Price))
    db.execute(delete(Product))
    db.execute(delete(PriceSource))
    db.execute(delete(Area))
    db.execute(delete(Category))
    db.commit()


def _already_seeded(db: Session) -> bool:
    return db.execute(select(Category.id).limit(1)).first() is not None


def _insert_categories(db: Session) -> dict[str, int]:
    rows = [{"name": name} for name in CATEGORIES]
    result = db.execute(insert(Category).returning(Category.id, Category.name), rows)
    name_to_id = {name: cat_id for cat_id, name in result.all()}
    db.commit()
    return name_to_id


def _insert_areas(db: Session) -> dict[str, int]:
    rows = [{"name": name, "city": city, "state": state} for name, city, state in AREAS]
    result = db.execute(insert(Area).returning(Area.id, Area.name), rows)
    name_to_id = {name: area_id for area_id, name in result.all()}
    db.commit()
    return name_to_id


def _insert_price_sources(db: Session) -> dict[str, int]:
    rows = [
        {"name": name, "source_type": source_type, "website_url": url, "description": desc}
        for name, source_type, url, desc in PRICE_SOURCES
    ]
    result = db.execute(insert(PriceSource).returning(PriceSource.id, PriceSource.name), rows)
    name_to_id = {name: source_id for source_id, name in result.all()}
    db.commit()
    return name_to_id


def _insert_products(db: Session, category_ids: dict[str, int]) -> list[dict]:
    """Returns a list of dicts: {id, name, category, quantity, unit, base_price}."""
    rows = []
    meta = []
    for category, variants in PRODUCT_CATALOG.items():
        for name, brand, quantity, unit, base_price in variants:
            norm_qty, norm_unit = normalize(quantity, unit)
            rows.append(
                {
                    "name": name,
                    "category_id": category_ids[category],
                    "brand": brand,
                    "quantity": quantity,
                    "unit": unit,
                    "normalized_quantity": norm_qty,
                    "normalized_unit": norm_unit,
                    "description": f"{name} ({quantity} {unit}) — {brand}",
                }
            )
            meta.append({"name": name, "category": category, "base_price": base_price})

    result = db.execute(insert(Product).returning(Product.id), rows)
    ids = [row[0] for row in result.all()]
    db.commit()

    for product_id, m in zip(ids, meta, strict=True):
        m["id"] = product_id
    return meta


def _generate_price_history(
    rng: random.Random, latest_price: float, points: int, weeks_between: int
) -> list[tuple[datetime, float]]:
    """A mild random walk ending near `latest_price`, oldest first."""
    now = datetime.now(timezone.utc)
    prices = [latest_price]
    price = latest_price
    for _ in range(points - 1):
        price = price / (1 + rng.uniform(-0.03, 0.035))
        prices.append(round(max(price, 1.0), 2))
    prices.reverse()

    timestamps = [now - timedelta(weeks=weeks_between * (points - 1 - i)) for i in range(points)]
    return list(zip(timestamps, prices, strict=True))


def _insert_prices(
    db: Session,
    rng: random.Random,
    products: list[dict],
    source_ids: dict[str, int],
    area_ids: dict[str, int],
) -> int:
    area_names = list(area_ids.keys())
    # Deterministic per-area "cost of living" variation.
    area_multiplier = {name: round(rng.uniform(0.95, 1.08), 3) for name in area_names}

    rows: list[dict] = []
    for product in products:
        for source_name, source_id in source_ids.items():
            if product["category"] not in SOURCE_CATEGORY_COVERAGE[source_name]:
                continue
            if rng.random() > PRODUCT_INCLUSION_PROBABILITY:
                continue

            k = rng.randint(max(1, int(len(area_names) * MIN_AREA_COVERAGE_FRACTION)), len(area_names))
            covered_areas = rng.sample(area_names, k=k)

            for area_name in covered_areas:
                area_id = area_ids[area_name]
                latest_price = round(
                    product["base_price"] * SOURCE_PRICE_MULTIPLIER[source_name] * area_multiplier[area_name],
                    2,
                )
                history = _generate_price_history(rng, latest_price, HISTORY_POINTS, WEEKS_BETWEEN_POINTS)
                for idx, (recorded_at, price) in enumerate(history):
                    is_latest = idx == len(history) - 1
                    is_available = not (is_latest and rng.random() < 0.05)
                    rows.append(
                        {
                            "product_id": product["id"],
                            "source_id": source_id,
                            "area_id": area_id,
                            "price": price,
                            "currency": "INR",
                            "recorded_at": recorded_at,
                            "data_source_type": "seed_synthetic",
                            "source_reference": None,
                            "is_available": is_available,
                        }
                    )

    batch_size = 2000
    for start in range(0, len(rows), batch_size):
        db.execute(insert(Price), rows[start : start + batch_size])
    db.commit()
    return len(rows)


def run(reset: bool = False) -> None:
    db = SessionLocal()
    try:
        if _already_seeded(db):
            if not reset:
                print("Database already has seed data. Re-run with --reset to wipe and reseed.")
                return
            print("Wiping existing seed-managed tables...")
            _wipe_seed_tables(db)

        rng = random.Random(RNG_SEED)

        print("Seeding categories...")
        category_ids = _insert_categories(db)

        print("Seeding areas...")
        area_ids = _insert_areas(db)

        print("Seeding price sources...")
        source_ids = _insert_price_sources(db)

        print("Seeding products...")
        products = _insert_products(db, category_ids)

        print("Seeding price history (this is the slow step)...")
        count = _insert_prices(db, rng, products, source_ids, area_ids)

        print(
            f"Done. {len(category_ids)} categories, {len(area_ids)} areas, "
            f"{len(source_ids)} price sources, {len(products)} products, {count} price records."
        )
    finally:
        db.close()
