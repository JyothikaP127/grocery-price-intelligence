from sqlalchemy import func, select

from app.models.area import Area
from app.models.category import Category
from app.models.price import DataSourceType, Price
from app.models.price_source import PriceSource
from app.models.product import Product
from app.seed.data import AREAS, CATEGORIES, PRICE_SOURCES


def test_seed_counts_match_curated_data(db):
    assert db.execute(select(func.count()).select_from(Category)).scalar_one() == len(CATEGORIES)
    assert db.execute(select(func.count()).select_from(Area)).scalar_one() == len(AREAS)
    assert db.execute(select(func.count()).select_from(PriceSource)).scalar_one() == len(PRICE_SOURCES)


def test_seed_product_count_within_expected_range(db):
    count = db.execute(select(func.count()).select_from(Product)).scalar_one()
    assert 50 <= count <= 150


def test_seed_has_historical_price_records(db):
    count = db.execute(select(func.count()).select_from(Price)).scalar_one()
    assert count > 1000, "expected many historical price points, not just current prices"


def test_all_seed_prices_are_tagged_synthetic(db):
    non_synthetic = db.execute(
        select(func.count()).select_from(Price).where(Price.data_source_type != DataSourceType.seed_synthetic)
    ).scalar_one()
    assert non_synthetic == 0


def test_not_every_product_available_from_every_source(db):
    """Sanity check that the seed data is NOT unrealistically uniform."""
    product_count = db.execute(select(func.count()).select_from(Product)).scalar_one()
    source_count = db.execute(select(func.count()).select_from(PriceSource)).scalar_one()
    distinct_pairs = len(db.execute(select(Price.product_id, Price.source_id).distinct()).all())
    assert distinct_pairs < product_count * source_count


def test_seed_is_deterministic_on_reset(db):
    from app.seed.seed import run as seed_run

    before = db.execute(select(func.count()).select_from(Price)).scalar_one()
    seed_run(reset=True)
    db.expire_all()
    after = db.execute(select(func.count()).select_from(Price)).scalar_one()
    assert before == after
