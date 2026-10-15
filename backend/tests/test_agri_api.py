"""Phase 7A: agricultural read-API tests.

Seeds a small, uniquely-named slice of real-shaped agri data directly via
the existing (tested) ingestion repo functions — this is test fixture
data, never written to or presented by the production app as real
observations. Tests run against the real test Postgres database (shared
across the whole test session — other test files also insert agri rows),
so assertions use unique fixture names and `>=`/membership checks rather
than exact totals where other tests' data could also contribute.
"""
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal

from app.models.agri_ingestion_run import IngestionStatus
from app.repositories import agri_repo


def _seed_agri_data(db):
    d1 = agri_repo.get_or_create_district(db, "API Test District One")
    m1 = agri_repo.get_or_create_market(db, "API Test Market Alpha", d1.id)
    m2 = agri_repo.get_or_create_market(db, "API Test Market Beta", d1.id)
    c1 = agri_repo.get_or_create_commodity(db, "API Test Onion")
    c2 = agri_repo.get_or_create_commodity(db, "API Test Tomato")
    now = datetime.now(timezone.utc)

    def row(**kw):
        base = dict(
            district_id=d1.id, variety="Local", grade="Local", is_anomalous=False, anomaly_reason=None,
            upstream_record_id=None, retrieved_at=now, ingestion_run_id=None,
        )
        base.update(kw)
        return base

    rows = [
        row(market_id=m1.id, commodity_id=c1.id, variety="Local", arrival_date=date(2026, 9, 1),
            min_price=Decimal("100"), max_price=Decimal("200"), modal_price=Decimal("150")),
        row(market_id=m1.id, commodity_id=c1.id, variety="Puna", arrival_date=date(2026, 9, 1),
            min_price=Decimal("110"), max_price=Decimal("210"), modal_price=Decimal("160")),
        row(market_id=m2.id, commodity_id=c1.id, variety="Local", arrival_date=date(2026, 9, 1),
            min_price=Decimal("90"), max_price=Decimal("180"), modal_price=Decimal("140")),
        row(market_id=m1.id, commodity_id=c1.id, variety="Local", arrival_date=date(2026, 9, 2),
            min_price=Decimal("105"), max_price=Decimal("205"), modal_price=Decimal("155")),
        row(market_id=m2.id, commodity_id=c2.id, variety="Local", arrival_date=date(2026, 9, 1),
            min_price=Decimal("50"), max_price=Decimal("100"), modal_price=Decimal("20"),
            is_anomalous=True, anomaly_reason="modal_outside_min_max"),
        # Exact "today" marker so freshness tests have a deterministic, collision-free latest date.
        row(market_id=m1.id, commodity_id=c1.id, variety="TodayMarker", arrival_date=date.today(),
            min_price=Decimal("999"), max_price=Decimal("999"), modal_price=Decimal("999")),
    ]
    agri_repo.upsert_observations_batch(db, rows)
    db.commit()
    return {"district": d1, "market1": m1, "market2": m2, "onion": c1, "tomato": c2}


# ---------------------------------------------------------------------------
# Catalog endpoints
# ---------------------------------------------------------------------------

def test_list_districts_includes_seeded_district_with_market_count(client, db):
    seed = _seed_agri_data(db)
    resp = client.get("/agri/districts")
    assert resp.status_code == 200
    districts = resp.json()["districts"]
    mine = next(d for d in districts if d["id"] == seed["district"].id)
    assert mine["name"] == "API Test District One"
    assert mine["market_count"] >= 2  # market1 + market2, possibly more from other tests


def test_list_markets_filtered_by_district(client, db):
    seed = _seed_agri_data(db)
    resp = client.get(f"/agri/markets?district_id={seed['district'].id}")
    assert resp.status_code == 200
    names = {m["name"] for m in resp.json()["markets"]}
    assert "API Test Market Alpha" in names
    assert "API Test Market Beta" in names
    for m in resp.json()["markets"]:
        if m["name"].startswith("API Test Market"):
            assert m["district"]["id"] == seed["district"].id


def test_list_markets_invalid_district_returns_404(client):
    resp = client.get("/agri/markets?district_id=999999999")
    assert resp.status_code == 404


def test_list_markets_exposes_crawl_status_field(client, db):
    seed = _seed_agri_data(db)
    resp = client.get(f"/agri/markets?district_id={seed['district'].id}")
    markets = resp.json()["markets"]
    mine = next(m for m in markets if m["id"] == seed["market1"].id)
    assert "crawl_status" in mine  # None/pending is fine — field must exist


def test_list_commodities_search_filters_by_substring(client, db):
    _seed_agri_data(db)
    resp = client.get("/agri/commodities?search=API Test Onion")
    assert resp.status_code == 200
    names = [c["name"] for c in resp.json()["commodities"]]
    assert "API Test Onion" in names
    assert "API Test Tomato" not in names


def test_list_commodities_no_search_returns_all(client, db):
    _seed_agri_data(db)
    resp = client.get("/agri/commodities")
    names = {c["name"] for c in resp.json()["commodities"]}
    assert "API Test Onion" in names
    assert "API Test Tomato" in names


def test_list_commodities_search_with_no_match_returns_empty_list(client):
    resp = client.get("/agri/commodities?search=ZzNoSuchCommodityZz")
    assert resp.status_code == 200
    assert resp.json()["commodities"] == []


# ---------------------------------------------------------------------------
# Latest prices: pagination, filters, validation
# ---------------------------------------------------------------------------

def test_latest_prices_filters_and_pagination(client, db):
    seed = _seed_agri_data(db)
    resp = client.get(f"/agri/prices/latest?commodity_id={seed['onion'].id}&limit=2&offset=0")
    assert resp.status_code == 200
    body = resp.json()
    assert body["limit"] == 2
    assert body["offset"] == 0
    assert len(body["observations"]) == 2
    assert body["total"] >= 4  # at least the 4 onion rows seeded (3 historical + today marker)
    for obs in body["observations"]:
        assert obs["commodity"]["id"] == seed["onion"].id


def test_latest_prices_offset_moves_window(client, db):
    seed = _seed_agri_data(db)
    first = client.get(f"/agri/prices/latest?commodity_id={seed['onion'].id}&limit=1&offset=0").json()
    second = client.get(f"/agri/prices/latest?commodity_id={seed['onion'].id}&limit=1&offset=1").json()
    assert first["observations"][0]["id"] != second["observations"][0]["id"]


def test_latest_prices_district_and_market_filters_combine(client, db):
    seed = _seed_agri_data(db)
    resp = client.get(
        f"/agri/prices/latest?district_id={seed['district'].id}&market_id={seed['market2'].id}&commodity_id={seed['tomato'].id}"
    )
    body = resp.json()
    assert body["total"] == 1
    assert body["observations"][0]["market"]["id"] == seed["market2"].id
    assert body["observations"][0]["is_anomalous"] is True
    assert body["observations"][0]["anomaly_reason"] == "modal_outside_min_max"


def test_latest_prices_invalid_commodity_404(client):
    resp = client.get("/agri/prices/latest?commodity_id=999999999")
    assert resp.status_code == 404


def test_latest_prices_invalid_market_404(client):
    resp = client.get("/agri/prices/latest?market_id=999999999")
    assert resp.status_code == 404


def test_latest_prices_invalid_district_404(client):
    resp = client.get("/agri/prices/latest?district_id=999999999")
    assert resp.status_code == 404


def test_latest_prices_valid_filters_zero_rows_returns_empty_not_error(client, db):
    seed = _seed_agri_data(db)
    resp = client.get(f"/agri/prices/latest?market_id={seed['market1'].id}&commodity_id={seed['tomato'].id}")
    assert resp.status_code == 200
    body = resp.json()
    assert body["observations"] == []
    assert body["total"] == 0


def test_latest_prices_limit_over_max_rejected(client):
    resp = client.get("/agri/prices/latest?limit=201")
    assert resp.status_code == 422


def test_latest_prices_negative_offset_rejected(client):
    resp = client.get("/agri/prices/latest?offset=-1")
    assert resp.status_code == 422


def test_latest_prices_default_pagination(client):
    resp = client.get("/agri/prices/latest")
    assert resp.status_code == 200
    body = resp.json()
    assert body["limit"] == 50
    assert body["offset"] == 0


# ---------------------------------------------------------------------------
# History
# ---------------------------------------------------------------------------

def test_history_market_specific_mode(client, db):
    seed = _seed_agri_data(db)
    resp = client.get(f"/agri/prices/history?commodity_id={seed['onion'].id}&market_id={seed['market1'].id}")
    assert resp.status_code == 200
    body = resp.json()
    assert body["mode"] == "market_specific"
    dates = {p["arrival_date"] for p in body["series"]}
    assert "2026-09-01" in dates and "2026-09-02" in dates
    for p in body["series"]:
        assert p["data_points"] is None  # only meaningful for state_average


def test_history_state_average_mode_when_market_omitted(client, db):
    seed = _seed_agri_data(db)
    resp = client.get(f"/agri/prices/history?commodity_id={seed['onion'].id}")
    assert resp.status_code == 200
    body = resp.json()
    assert body["mode"] == "state_average"
    point = next(p for p in body["series"] if p["arrival_date"] == "2026-09-01")
    assert point["data_points"] >= 3  # market1 (2 varieties) + market2 (1) that day
    assert point["is_anomalous"] is None  # an average has no single anomaly flag


def test_history_date_range_filter(client, db):
    seed = _seed_agri_data(db)
    resp = client.get(
        f"/agri/prices/history?commodity_id={seed['onion'].id}&market_id={seed['market1'].id}"
        "&from_date=2026-09-02&to_date=2026-09-02"
    )
    body = resp.json()
    assert [p["arrival_date"] for p in body["series"]] == ["2026-09-02"]


def test_history_missing_required_commodity_id_422(client):
    resp = client.get("/agri/prices/history")
    assert resp.status_code == 422


def test_history_invalid_commodity_404(client):
    resp = client.get("/agri/prices/history?commodity_id=999999999")
    assert resp.status_code == 404


def test_history_invalid_market_404(client, db):
    seed = _seed_agri_data(db)
    resp = client.get(f"/agri/prices/history?commodity_id={seed['onion'].id}&market_id=999999999")
    assert resp.status_code == 404


def test_history_from_date_after_to_date_is_400(client, db):
    seed = _seed_agri_data(db)
    resp = client.get(
        f"/agri/prices/history?commodity_id={seed['onion'].id}&from_date=2026-09-02&to_date=2026-09-01"
    )
    assert resp.status_code == 400


# ---------------------------------------------------------------------------
# Comparisons
# ---------------------------------------------------------------------------

def test_compare_markets_defaults_to_latest_date(client, db):
    seed = _seed_agri_data(db)
    resp = client.get(f"/agri/compare/markets?commodity_id={seed['onion'].id}")
    assert resp.status_code == 200
    body = resp.json()
    assert body["arrival_date"] == date.today().isoformat()  # our "today marker" is the latest for onion
    assert any(m["market"]["id"] == seed["market1"].id for m in body["markets"])


def test_compare_markets_explicit_date_returns_multiple_varieties(client, db):
    seed = _seed_agri_data(db)
    resp = client.get(f"/agri/compare/markets?commodity_id={seed['onion'].id}&arrival_date=2026-09-01")
    body = resp.json()
    assert body["arrival_date"] == "2026-09-01"
    market1_entries = [m for m in body["markets"] if m["market"]["id"] == seed["market1"].id]
    assert {m["variety"] for m in market1_entries} == {"Local", "Puna"}  # both varieties present, not collapsed


def test_compare_markets_invalid_commodity_404(client):
    resp = client.get("/agri/compare/markets?commodity_id=999999999")
    assert resp.status_code == 404


def test_compare_markets_missing_required_param_422(client):
    resp = client.get("/agri/compare/markets")
    assert resp.status_code == 422


def test_compare_commodities_defaults_to_latest_date(client, db):
    seed = _seed_agri_data(db)
    resp = client.get(f"/agri/compare/commodities?market_id={seed['market2'].id}")
    assert resp.status_code == 200
    body = resp.json()
    assert any(c["commodity"]["id"] == seed["tomato"].id for c in body["commodities"])


def test_compare_commodities_invalid_market_404(client):
    resp = client.get("/agri/compare/commodities?market_id=999999999")
    assert resp.status_code == 404


# ---------------------------------------------------------------------------
# Dashboard & freshness
# ---------------------------------------------------------------------------

def test_dashboard_summary_reflects_real_counts(client, db):
    _seed_agri_data(db)
    resp = client.get("/agri/dashboard/summary")
    assert resp.status_code == 200
    body = resp.json()
    assert body["total_observations"] >= 6
    assert body["districts_covered"] >= 1
    assert body["anomalous_observations"] >= 1
    assert isinstance(body["full_coverage_achieved"], bool)
    assert body["known_markets_total"] >= body["markets_completed"]
    assert body["ingestion_state"] in ("not_initialized", "running", "succeeded", "partial", "failed")
    assert isinstance(body["rate_limited_during_last_run"], bool)


def test_dashboard_summary_executes_at_most_three_database_round_trips(client, db):
    """Performance regression test: dashboard_counts() + the ingestion-run
    lookup used to be 10 separate round trips (one per metric, plus a
    redundant second fetch of agri_ingestion_runs). Conditional aggregation
    collapsed this to 3 — one for the observations table, one for the crawl
    checkpoint table, one for the latest ingestion run. Counts actual SQL
    executions via SQLAlchemy's event hook rather than asserting a specific
    query's shape, so it catches any future regression back to N separate
    round trips regardless of how the queries are written."""
    from sqlalchemy import event

    _seed_agri_data(db)
    engine = db.get_bind()
    statements = []

    def record(conn, cursor, statement, parameters, context, executemany):
        statements.append(statement)

    event.listen(engine, "before_cursor_execute", record)
    try:
        resp = client.get("/agri/dashboard/summary")
    finally:
        event.remove(engine, "before_cursor_execute", record)

    assert resp.status_code == 200
    assert len(statements) <= 3, (
        f"expected at most 3 DB round trips for /agri/dashboard/summary, saw {len(statements)}:\n"
        + "\n---\n".join(statements)
    )


# ---------------------------------------------------------------------------
# Ingestion-state messaging (never-ingested / running / partial / failed —
# the Phase 8 production follow-up: the dashboard previously always
# attributed "0 of 0 markets" to the upstream rate limit, which was false
# when no ingestion had ever run at all. The test DB is shared/cumulative
# across this whole session (see conftest.py), so "not_initialized" itself
# (run is None) can only be tested as a pure function — see
# test_agri_dashboard_service.py-style unit coverage below. These
# integration tests instead rely on "the row I just inserted has the
# highest id" to deterministically become the *latest* run regardless of
# what earlier tests already created.
# ---------------------------------------------------------------------------

def test_dashboard_reports_running_for_a_fresh_running_run(client, db):
    agri_repo.create_ingestion_run(db, started_at=datetime.now(timezone.utc))
    resp = client.get("/agri/dashboard/summary")
    assert resp.json()["ingestion_state"] == "running"


def test_dashboard_reports_failed_for_a_stale_abandoned_running_row(client, db):
    stale_start = datetime.now(timezone.utc) - timedelta(minutes=45)
    agri_repo.create_ingestion_run(db, started_at=stale_start)
    resp = client.get("/agri/dashboard/summary")
    # Still literally `status='running'` in the DB (only the write path
    # reclassifies it) — the read-only dashboard must still report the
    # truth: a run "in progress" for 45 minutes is abandoned, not active.
    assert resp.json()["ingestion_state"] == "failed"


def test_dashboard_reports_failed_with_error_summary_for_a_genuinely_failed_run(client, db):
    run = agri_repo.create_ingestion_run(db, started_at=datetime.now(timezone.utc))
    agri_repo.finalize_ingestion_run(
        db, run, completed_at=datetime.now(timezone.utc), status=IngestionStatus.failed,
        error_summary="upstream returned 500 for every market",
    )
    resp = client.get("/agri/dashboard/summary")
    body = resp.json()
    assert body["ingestion_state"] == "failed"
    assert body["last_ingestion_error"] == "upstream returned 500 for every market"


def test_dashboard_only_attributes_partial_coverage_to_rate_limit_when_evidenced(client, db):
    run = agri_repo.create_ingestion_run(db, started_at=datetime.now(timezone.utc))
    agri_repo.finalize_ingestion_run(
        db, run, completed_at=datetime.now(timezone.utc), status=IngestionStatus.partial,
        failed_requests_429=0,
    )
    resp = client.get("/agri/dashboard/summary")
    body = resp.json()
    assert body["ingestion_state"] == "partial"
    assert body["rate_limited_during_last_run"] is False  # no 429s recorded — must not claim rate limiting


def test_dashboard_reports_rate_limited_flag_when_evidenced(client, db):
    run = agri_repo.create_ingestion_run(db, started_at=datetime.now(timezone.utc))
    agri_repo.finalize_ingestion_run(
        db, run, completed_at=datetime.now(timezone.utc), status=IngestionStatus.partial,
        failed_requests_429=7,
    )
    resp = client.get("/agri/dashboard/summary")
    assert resp.json()["rate_limited_during_last_run"] is True


def test_dashboard_reports_succeeded_for_a_clean_completed_run(client, db):
    run = agri_repo.create_ingestion_run(db, started_at=datetime.now(timezone.utc))
    agri_repo.finalize_ingestion_run(
        db, run, completed_at=datetime.now(timezone.utc), status=IngestionStatus.succeeded,
    )
    resp = client.get("/agri/dashboard/summary")
    assert resp.json()["ingestion_state"] == "succeeded"


def test_list_commodities_search_is_case_insensitive(client, db):
    _seed_agri_data(db)
    resp = client.get("/agri/commodities?search=api test onion")
    assert resp.status_code == 200
    names = [c["name"] for c in resp.json()["commodities"]]
    assert "API Test Onion" in names


def test_dashboard_known_markets_total_reflects_discovered_not_just_attempted(client, db):
    """Regression test for a bug caught while implementing this endpoint:
    known_markets_total must reflect the full discovered universe (from the
    latest ingestion run's markets_discovered), not just the count of
    checkpoint rows — a market only gets a checkpoint row once a crawl
    actually reaches it, so checkpoint-row-count alone silently
    under-counts markets that are known about but never yet attempted."""
    run = agri_repo.create_ingestion_run(db, started_at=datetime.now(timezone.utc))
    agri_repo.finalize_ingestion_run(
        db, run, completed_at=datetime.now(timezone.utc), status=IngestionStatus.partial,
        markets_discovered=999,  # deliberately far above any plausible checkpoint-row count
    )
    resp = client.get("/agri/dashboard/summary")
    assert resp.json()["known_markets_total"] >= 999


def test_freshness_computes_days_since_from_real_dates(client, db):
    _seed_agri_data(db)
    resp = client.get("/agri/meta/freshness")
    assert resp.status_code == 200
    body = resp.json()
    assert body["latest_observation_date"] == date.today().isoformat()
    assert body["days_since_latest_observation"] == 0
    assert body["is_stale"] is False
    assert "data.gov.in" in body["source_name"]


# ---------------------------------------------------------------------------
# Watchlist (auth required)
# ---------------------------------------------------------------------------

def test_watchlist_requires_auth(client):
    assert client.get("/agri/watchlist").status_code == 401
    assert client.post("/agri/watchlist", json={"watch_type": "commodity", "commodity_id": 1}).status_code == 401
    assert client.delete("/agri/watchlist/1").status_code == 401


def test_watchlist_add_list_and_remove_commodity(client, db, make_user):
    seed = _seed_agri_data(db)
    user = make_user()

    create_resp = client.post(
        "/agri/watchlist", json={"watch_type": "commodity", "commodity_id": seed["onion"].id},
        headers=user["headers"],
    )
    assert create_resp.status_code == 201
    item = create_resp.json()
    assert item["watch_type"] == "commodity"
    assert item["commodity"]["id"] == seed["onion"].id
    assert item["market"] is None

    list_resp = client.get("/agri/watchlist", headers=user["headers"])
    assert any(i["id"] == item["id"] for i in list_resp.json())

    del_resp = client.delete(f"/agri/watchlist/{item['id']}", headers=user["headers"])
    assert del_resp.status_code == 204
    list_after = client.get("/agri/watchlist", headers=user["headers"]).json()
    assert not any(i["id"] == item["id"] for i in list_after)


def test_watchlist_add_is_idempotent(client, db, make_user):
    seed = _seed_agri_data(db)
    user = make_user()
    body = {"watch_type": "market", "market_id": seed["market1"].id}
    first = client.post("/agri/watchlist", json=body, headers=user["headers"]).json()
    second = client.post("/agri/watchlist", json=body, headers=user["headers"]).json()
    assert first["id"] == second["id"]


def test_watchlist_commodity_market_pair(client, db, make_user):
    seed = _seed_agri_data(db)
    user = make_user()
    resp = client.post(
        "/agri/watchlist",
        json={"watch_type": "commodity_market_pair", "commodity_id": seed["onion"].id, "market_id": seed["market1"].id},
        headers=user["headers"],
    )
    assert resp.status_code == 201
    item = resp.json()
    assert item["commodity"]["id"] == seed["onion"].id
    assert item["market"]["id"] == seed["market1"].id


def test_watchlist_shape_mismatch_rejected(client, make_user):
    user = make_user()
    # 'commodity' type with no commodity_id — invalid shape
    resp = client.post("/agri/watchlist", json={"watch_type": "commodity"}, headers=user["headers"])
    assert resp.status_code == 400


def test_watchlist_nonexistent_commodity_404(client, make_user):
    user = make_user()
    resp = client.post(
        "/agri/watchlist", json={"watch_type": "commodity", "commodity_id": 999999999}, headers=user["headers"]
    )
    assert resp.status_code == 404


def test_watchlist_delete_nonexistent_item_404(client, make_user):
    user = make_user()
    resp = client.delete("/agri/watchlist/999999999", headers=user["headers"])
    assert resp.status_code == 404


def test_watchlist_cannot_delete_another_users_item(client, db, make_user):
    seed = _seed_agri_data(db)
    user_a = make_user()
    user_b = make_user()
    item = client.post(
        "/agri/watchlist", json={"watch_type": "commodity", "commodity_id": seed["onion"].id},
        headers=user_a["headers"],
    ).json()
    resp = client.delete(f"/agri/watchlist/{item['id']}", headers=user_b["headers"])
    assert resp.status_code == 404  # not visible/owned by user_b


# ---------------------------------------------------------------------------
# Grocery regression spot-check — the new agri routes must not have
# disturbed existing grocery endpoints.
# ---------------------------------------------------------------------------

def test_grocery_products_endpoint_still_works(client):
    resp = client.get("/products", params={"limit": 1})
    assert resp.status_code == 200


def test_grocery_categories_endpoint_still_works(client):
    resp = client.get("/categories")
    assert resp.status_code == 200
