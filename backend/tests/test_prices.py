from decimal import Decimal

from sqlalchemy import func, select

from app.models.price import Price


def _any_product_area_with_multiple_sources(db) -> tuple[int, int]:
    """Pick a (product_id, area_id) pair that actually has price rows from
    more than one source, so comparison/lowest-price tests are meaningful.
    Queried from the DB rather than hardcoded, since exact seed coverage
    depends on the (deterministic, but non-obvious) random sampling."""
    stmt = (
        select(Price.product_id, Price.area_id, func.count(func.distinct(Price.source_id)).label("n"))
        .group_by(Price.product_id, Price.area_id)
        .having(func.count(func.distinct(Price.source_id)) > 1)
        .order_by(func.count(func.distinct(Price.source_id)).desc())
        .limit(1)
    )
    row = db.execute(stmt).first()
    assert row is not None, "seed data should contain at least one product+area with multiple sources"
    return row.product_id, row.area_id


def test_list_prices_for_product_and_area(client, db):
    product_id, area_id = _any_product_area_with_multiple_sources(db)

    response = client.get("/prices", params={"product_id": product_id, "area_id": area_id})
    assert response.status_code == 200
    body = response.json()
    assert len(body) > 0
    assert all(p["product_id"] == product_id and p["area_id"] == area_id for p in body)


def test_compare_prices_groups_by_source_and_sorts_ascending(client, db):
    product_id, area_id = _any_product_area_with_multiple_sources(db)

    response = client.get("/prices/compare", params={"product_id": product_id, "area_id": area_id})
    assert response.status_code == 200
    body = response.json()

    assert body["product_id"] == product_id
    assert body["area_id"] == area_id

    entries = body["entries"]
    assert len(entries) >= 2

    source_ids = [e["source_id"] for e in entries]
    assert len(source_ids) == len(set(source_ids)), "one entry per source, not per history row"

    prices = [Decimal(e["price"]) for e in entries]
    assert prices == sorted(prices), "entries must be sorted cheapest first"


def test_compare_prices_flags_the_lowest_price(client, db):
    product_id, area_id = _any_product_area_with_multiple_sources(db)

    body = client.get("/prices/compare", params={"product_id": product_id, "area_id": area_id}).json()
    entries = body["entries"]

    lowest_flagged = [e for e in entries if e["is_lowest"]]
    assert len(lowest_flagged) == 1
    assert Decimal(lowest_flagged[0]["price"]) == Decimal(body["lowest_price"])
    assert Decimal(lowest_flagged[0]["price"]) == min(Decimal(e["price"]) for e in entries)


def test_compare_prices_marks_demo_data(client, db):
    product_id, area_id = _any_product_area_with_multiple_sources(db)

    body = client.get("/prices/compare", params={"product_id": product_id, "area_id": area_id}).json()
    assert all(e["is_demo_data"] for e in body["entries"])


def test_compare_prices_invalid_product_returns_404(client, db):
    _, area_id = _any_product_area_with_multiple_sources(db)
    response = client.get("/prices/compare", params={"product_id": 999999999, "area_id": area_id})
    assert response.status_code == 404


def test_compare_prices_invalid_area_returns_404(client, db):
    product_id, _ = _any_product_area_with_multiple_sources(db)
    response = client.get("/prices/compare", params={"product_id": product_id, "area_id": 999999999})
    assert response.status_code == 404


def test_list_prices_invalid_source_returns_404(client):
    response = client.get("/prices", params={"source_id": 999999999})
    assert response.status_code == 404
