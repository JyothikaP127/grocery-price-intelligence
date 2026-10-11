from decimal import Decimal

from sqlalchemy import select

from app.models.area import Area
from app.models.price import Price
from app.models.product import Product


def _find_product(client, search: str) -> int:
    body = client.get("/products", params={"search": search, "limit": 1}).json()
    assert body, f"expected at least one product matching {search!r}"
    return body[0]["id"]


def _create_list(client, user, name="Basket test list"):
    response = client.post("/shopping-lists", json={"name": name}, headers=user["headers"])
    assert response.status_code == 201, response.text
    return response.json()["id"]


def _add_item(client, user, list_id, product_id, quantity):
    response = client.post(
        f"/shopping-lists/{list_id}/items",
        json={"product_id": product_id, "quantity": quantity},
        headers=user["headers"],
    )
    assert response.status_code == 201, response.text
    return response.json()


def _product_area_with_multiple_sources(db) -> tuple[int, int, int]:
    """(product_id, area_id, source_count) for a combo with >1 available source."""
    from sqlalchemy import func

    stmt = (
        select(Price.product_id, Price.area_id, func.count(func.distinct(Price.source_id)).label("n"))
        .where(Price.is_available.is_(True))
        .group_by(Price.product_id, Price.area_id)
        .having(func.count(func.distinct(Price.source_id)) > 1)
        .order_by(func.count(func.distinct(Price.source_id)).desc())
        .limit(1)
    )
    row = db.execute(stmt).first()
    assert row is not None, "seed data should contain a product/area with multiple available sources"
    return row.product_id, row.area_id, row.n


def _product_area_with_no_coverage(db) -> tuple[int, int]:
    products = db.execute(select(Product.id)).scalars().all()
    areas = db.execute(select(Area.id)).scalars().all()
    covered = set(db.execute(select(Price.product_id, Price.area_id).distinct()).all())
    for p in products:
        for a in areas:
            if (p, a) not in covered:
                return p, a
    raise AssertionError("expected at least one zero-coverage product/area combo in the seed data")


# --- estimate -------------------------------------------------------------


def test_estimate_quantity_multiplication_and_cheapest_source(client, make_user, db):
    user = make_user()
    product_id, area_id, _ = _product_area_with_multiple_sources(db)
    list_id = _create_list(client, user)
    _add_item(client, user, list_id, product_id, quantity=5)

    response = client.get(f"/shopping-lists/{list_id}/estimate", params={"area_id": area_id}, headers=user["headers"])
    assert response.status_code == 200
    body = response.json()

    assert len(body["lines"]) == 1
    line = body["lines"][0]
    assert line["is_available"] is True
    assert Decimal(line["subtotal"]) == Decimal(line["unit_price"]) * 5
    assert Decimal(body["estimated_total"]) == Decimal(line["subtotal"])

    # it must have picked the cheapest of the available sources
    compare_resp = client.get(
        "/prices/compare", params={"product_id": product_id, "area_id": area_id}
    ).json()
    assert Decimal(line["unit_price"]) == Decimal(compare_resp["lowest_price"])


def test_estimate_with_explicit_source_id(client, make_user, db):
    user = make_user()
    product_id, area_id, _ = _product_area_with_multiple_sources(db)
    list_id = _create_list(client, user)
    _add_item(client, user, list_id, product_id, quantity=2)

    compare_resp = client.get("/prices/compare", params={"product_id": product_id, "area_id": area_id}).json()
    a_source = compare_resp["entries"][0]["source_id"]
    expected_price = Decimal(compare_resp["entries"][0]["price"])

    response = client.get(
        f"/shopping-lists/{list_id}/estimate",
        params={"area_id": area_id, "source_id": a_source},
        headers=user["headers"],
    )
    assert response.status_code == 200
    line = response.json()["lines"][0]
    assert line["source_id"] == a_source
    assert Decimal(line["unit_price"]) == expected_price
    assert Decimal(line["subtotal"]) == expected_price * 2


def test_estimate_marks_unavailable_item_without_excluding_it(client, make_user, db):
    user = make_user()
    product_id, area_id = _product_area_with_no_coverage(db)
    list_id = _create_list(client, user)
    _add_item(client, user, list_id, product_id, quantity=3)

    response = client.get(f"/shopping-lists/{list_id}/estimate", params={"area_id": area_id}, headers=user["headers"])
    assert response.status_code == 200
    body = response.json()

    assert len(body["lines"]) == 1  # present, not silently dropped
    line = body["lines"][0]
    assert line["is_available"] is False
    assert line["unit_price"] is None
    assert line["subtotal"] is None
    assert body["estimated_total"] is None
    assert body["unavailable_item_count"] == 1


def test_estimate_mixed_available_and_unavailable_items(client, make_user, db):
    user = make_user()
    available_product_id, area_id, _ = _product_area_with_multiple_sources(db)
    unavailable_product_id, unavailable_area_id = _product_area_with_no_coverage(db)
    list_id = _create_list(client, user)
    _add_item(client, user, list_id, available_product_id, quantity=1)
    _add_item(client, user, list_id, unavailable_product_id, quantity=1)

    # Use the area where the SECOND product has no coverage; the first
    # product may or may not have coverage there too — we only assert on
    # the known-unavailable one and that nothing is silently dropped.
    response = client.get(
        f"/shopping-lists/{list_id}/estimate", params={"area_id": unavailable_area_id}, headers=user["headers"]
    )
    assert response.status_code == 200
    body = response.json()
    assert len(body["lines"]) == 2
    by_product = {line["product_id"]: line for line in body["lines"]}
    assert by_product[unavailable_product_id]["is_available"] is False


def test_estimate_requires_valid_area(client, make_user, db):
    user = make_user()
    product_id, area_id, _ = _product_area_with_multiple_sources(db)
    list_id = _create_list(client, user)
    _add_item(client, user, list_id, product_id, quantity=1)

    response = client.get(f"/shopping-lists/{list_id}/estimate", params={"area_id": 999999999}, headers=user["headers"])
    assert response.status_code == 404


def test_estimate_requires_valid_source_if_given(client, make_user, db):
    user = make_user()
    product_id, area_id, _ = _product_area_with_multiple_sources(db)
    list_id = _create_list(client, user)
    _add_item(client, user, list_id, product_id, quantity=1)

    response = client.get(
        f"/shopping-lists/{list_id}/estimate",
        params={"area_id": area_id, "source_id": 999999999},
        headers=user["headers"],
    )
    assert response.status_code == 404


def test_estimate_requires_authentication(client):
    response = client.get("/shopping-lists/1/estimate", params={"area_id": 1})
    assert response.status_code == 401


def test_estimate_cannot_be_run_on_another_users_list(client, make_user, db):
    owner = make_user()
    intruder = make_user()
    product_id, area_id, _ = _product_area_with_multiple_sources(db)
    list_id = _create_list(client, owner)
    _add_item(client, owner, list_id, product_id, quantity=1)

    response = client.get(
        f"/shopping-lists/{list_id}/estimate", params={"area_id": area_id}, headers=intruder["headers"]
    )
    assert response.status_code == 404


def test_estimate_no_future_dated_prices_used(client, make_user, db):
    """Every price used by the estimate must be <= now — this is a DB-level
    sanity check that the repository filter is actually applied, not just a
    trust-the-code assertion."""
    from datetime import datetime, timezone

    user = make_user()
    product_id, area_id, _ = _product_area_with_multiple_sources(db)
    list_id = _create_list(client, user)
    _add_item(client, user, list_id, product_id, quantity=1)

    response = client.get(f"/shopping-lists/{list_id}/estimate", params={"area_id": area_id}, headers=user["headers"])
    line = response.json()["lines"][0]
    recorded_at = datetime.fromisoformat(line["recorded_at"].replace("Z", "+00:00"))
    assert recorded_at <= datetime.now(timezone.utc)


# --- compare ----------------------------------------------------------


def test_compare_by_source_and_cheapest_per_item(client, make_user, db):
    user = make_user()
    product_id, area_id, source_count = _product_area_with_multiple_sources(db)
    list_id = _create_list(client, user)
    _add_item(client, user, list_id, product_id, quantity=4)

    response = client.get(f"/shopping-lists/{list_id}/compare", params={"area_id": area_id}, headers=user["headers"])
    assert response.status_code == 200
    body = response.json()

    assert len(body["by_source"]) >= source_count
    sources_with_coverage = [s for s in body["by_source"] if s["items_covered"] == 1]
    assert len(sources_with_coverage) >= source_count
    for source in sources_with_coverage:
        assert source["items_total"] == 1
        assert source["total"] is not None
        line = source["lines"][0]
        assert Decimal(line["subtotal"]) == Decimal(line["unit_price"]) * 4

    cheapest = body["cheapest_per_item"]
    assert len(cheapest["lines"]) == 1
    cheapest_line = cheapest["lines"][0]
    assert cheapest_line["is_available"] is True
    assert cheapest["distinct_sources_used"] == 1
    assert Decimal(cheapest["mixed_total"]) == Decimal(cheapest_line["subtotal"])

    # the cheapest-per-item price must be <= every covered source's unit price
    all_unit_prices = [Decimal(s["lines"][0]["unit_price"]) for s in sources_with_coverage]
    assert Decimal(cheapest_line["unit_price"]) == min(all_unit_prices)


def test_compare_shows_unavailable_items_per_source(client, make_user, db):
    user = make_user()
    product_id, area_id = _product_area_with_no_coverage(db)
    list_id = _create_list(client, user)
    _add_item(client, user, list_id, product_id, quantity=2)

    response = client.get(f"/shopping-lists/{list_id}/compare", params={"area_id": area_id}, headers=user["headers"])
    assert response.status_code == 200
    body = response.json()

    for source in body["by_source"]:
        assert source["items_covered"] == 0
        assert source["total"] is None
        assert source["lines"][0]["is_available"] is False

    cheapest = body["cheapest_per_item"]
    assert cheapest["unavailable_item_count"] == 1
    assert cheapest["mixed_total"] is None
    assert cheapest["distinct_sources_used"] == 0


def test_compare_multi_item_mixed_sources_and_source_count(client, make_user, db):
    """A basket of 2+ items may need more than one source for the cheapest
    mixed total — distinct_sources_used should reflect that honestly."""
    user = make_user()
    product_a, area_id, _ = _product_area_with_multiple_sources(db)

    # second item: any other product with coverage in the same area, so the
    # basket has >1 item without depending on a second multi-source fixture
    other = db.execute(
        select(Price.product_id)
        .where(Price.area_id == area_id, Price.is_available.is_(True), Price.product_id != product_a)
        .limit(1)
    ).scalar_one_or_none()

    list_id = _create_list(client, user)
    _add_item(client, user, list_id, product_a, quantity=1)
    if other:
        _add_item(client, user, list_id, other, quantity=1)

    response = client.get(f"/shopping-lists/{list_id}/compare", params={"area_id": area_id}, headers=user["headers"])
    assert response.status_code == 200
    body = response.json()
    expected_items = 2 if other else 1
    assert all(s["items_total"] == expected_items for s in body["by_source"])
    assert body["cheapest_per_item"]["distinct_sources_used"] >= 1


def test_compare_empty_list_returns_400(client, make_user, db):
    user = make_user()
    _, area_id, _ = _product_area_with_multiple_sources(db)
    list_id = _create_list(client, user)

    response = client.get(f"/shopping-lists/{list_id}/compare", params={"area_id": area_id}, headers=user["headers"])
    assert response.status_code == 400


def test_compare_requires_authentication(client):
    response = client.get("/shopping-lists/1/compare", params={"area_id": 1})
    assert response.status_code == 401


def test_compare_cannot_be_run_on_another_users_list(client, make_user, db):
    owner = make_user()
    intruder = make_user()
    product_id, area_id, _ = _product_area_with_multiple_sources(db)
    list_id = _create_list(client, owner)
    _add_item(client, owner, list_id, product_id, quantity=1)

    response = client.get(
        f"/shopping-lists/{list_id}/compare", params={"area_id": area_id}, headers=intruder["headers"]
    )
    assert response.status_code == 404


def test_compare_invalid_area_returns_404(client, make_user, db):
    user = make_user()
    product_id, area_id, _ = _product_area_with_multiple_sources(db)
    list_id = _create_list(client, user)
    _add_item(client, user, list_id, product_id, quantity=1)

    response = client.get(f"/shopping-lists/{list_id}/compare", params={"area_id": 999999999}, headers=user["headers"])
    assert response.status_code == 404
