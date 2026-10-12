"""Phase 6B/6C: agricultural ingestion tests.

These test the ingestion pipeline's logic (anomaly classification, upstream
record parsing, natural-key deduplication, HTTP-error classification,
checkpoint/resume behavior, run-status bookkeeping) against the real test
Postgres database (via the `db`/`client` fixtures — see conftest.py). HTTP
behavior is tested with httpx.MockTransport, NOT the real network — this
keeps tests fast/deterministic/offline, while the real crawl against the
live upstream (market discovery, 200-record-cap subdivision, the
substring-matching root cause) was verified live and is reported in the
Phase 6C report, not re-verified here. Any raw record dicts below are
synthetic test fixtures shaped like real verified upstream responses; they
are never written to the production database and are not presented
anywhere as real agricultural data.
"""
import json
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal

import httpx
from sqlalchemy import select

from app.models.agri_ingestion_run import IngestionStatus
from app.models.agri_market_crawl_status import CrawlStatus
from app.models.agri_price_observation import AgriPriceObservation
from app.repositories import agri_repo
from app.services.exceptions import ConflictError
from app.services.agri_ingestion_service import (
    PAGE_CAP,
    FetchOutcome,
    RunCounters,
    _classify_http_response,
    _http_get,
    _parse_retry_after,
    _subdivide_by_commodity,
    classify_anomaly,
    crawl_karnataka,
    ingest_records,
    normalize_record,
    run_ingestion,
)


# ---------------------------------------------------------------------------
# Anomaly classification (pure function, no DB)
# ---------------------------------------------------------------------------

def test_classify_anomaly_normal_record_is_not_anomalous():
    is_anomalous, reason = classify_anomaly(Decimal("1800"), Decimal("2000"), Decimal("2000"))
    assert is_anomalous is False
    assert reason is None


def test_classify_anomaly_min_greater_than_max():
    is_anomalous, reason = classify_anomaly(Decimal("3000"), Decimal("2500"), Decimal("2000"))
    assert is_anomalous is True
    assert reason == "min_price_gt_max_price"


def test_classify_anomaly_modal_below_min():
    is_anomalous, reason = classify_anomaly(Decimal("2000"), Decimal("3000"), Decimal("1800"))
    assert is_anomalous is True
    assert reason == "modal_outside_min_max"


def test_classify_anomaly_modal_above_max():
    is_anomalous, reason = classify_anomaly(Decimal("2000"), Decimal("3000"), Decimal("3500"))
    assert is_anomalous is True
    assert reason == "modal_outside_min_max"


def test_classify_anomaly_missing_field():
    is_anomalous, reason = classify_anomaly(Decimal("2000"), None, Decimal("2500"))
    assert is_anomalous is True
    assert reason == "missing_price_field"


def test_classify_anomaly_non_positive_price():
    is_anomalous, reason = classify_anomaly(Decimal("0"), Decimal("2000"), Decimal("1000"))
    assert is_anomalous is True
    assert reason == "non_positive_price"


# ---------------------------------------------------------------------------
# Upstream record parsing — shape verified live against mandi-api.onrender.com
# in the Phase 5B/6B investigations (a real Hunsur APMC Maize record).
# ---------------------------------------------------------------------------

def test_normalize_record_parses_real_upstream_shape():
    raw = {
        "id": 259120,
        "state": "Karnataka",
        "district": "Mysuru",
        "market": "Hunsur APMC",
        "commodity": "Maize",
        "variety": "Local",
        "grade": "Local",
        "arrival_date": "2026-09-24",
        "min_price": 1800,
        "max_price": 2000,
        "modal_price": 2000,
        "fetched_at": "2026-09-24T18:44:14.881+00:00",
    }
    norm = normalize_record(raw)
    assert norm.market_name == "Hunsur APMC"
    assert norm.district_name == "Mysuru"
    assert norm.commodity_name == "Maize"
    assert norm.variety == "Local"
    assert norm.grade == "Local"
    assert norm.arrival_date == date(2026, 9, 24)
    assert norm.min_price == Decimal("1800")
    assert norm.max_price == Decimal("2000")
    assert norm.modal_price == Decimal("2000")
    assert norm.upstream_record_id == 259120
    assert norm.is_anomalous is False


def test_normalize_record_handles_missing_optional_fields():
    raw = {"market": "Test APMC", "commodity": "Onion", "arrival_date": "2026-01-01"}
    norm = normalize_record(raw)
    assert norm.variety == ""
    assert norm.grade == ""
    assert norm.min_price is None
    assert norm.is_anomalous is True
    assert norm.anomaly_reason == "missing_price_field"


# ---------------------------------------------------------------------------
# Natural-key deduplication / duplicate prevention (real DB)
# ---------------------------------------------------------------------------

def test_upsert_observations_batch_natural_key_dedup_prevents_duplicates(db):
    market = agri_repo.get_or_create_market(db, "Test Dedup Market", None)
    commodity = agri_repo.get_or_create_commodity(db, "Test Dedup Commodity")
    now = datetime.now(timezone.utc)

    row = dict(
        market_id=market.id,
        commodity_id=commodity.id,
        district_id=None,
        variety="Local",
        grade="Medium",
        arrival_date=date(2026, 9, 24),
        min_price=Decimal("100"),
        max_price=Decimal("200"),
        modal_price=Decimal("150"),
        is_anomalous=False,
        anomaly_reason=None,
        upstream_record_id=111,
        retrieved_at=now,
        ingestion_run_id=None,
    )

    inserted, updated, skipped = agri_repo.upsert_observations_batch(db, [row])
    db.commit()
    assert (inserted, updated, skipped) == (1, 0, 0)

    inserted2, updated2, skipped2 = agri_repo.upsert_observations_batch(db, [row])
    db.commit()
    assert (inserted2, updated2, skipped2) == (0, 0, 1)

    rows = db.execute(
        select(AgriPriceObservation).where(
            AgriPriceObservation.market_id == market.id,
            AgriPriceObservation.commodity_id == commodity.id,
            AgriPriceObservation.arrival_date == date(2026, 9, 24),
        )
    ).scalars().all()
    assert len(rows) == 1


def test_upsert_observations_batch_updates_when_price_genuinely_changes(db):
    market = agri_repo.get_or_create_market(db, "Test Update Market", None)
    commodity = agri_repo.get_or_create_commodity(db, "Test Update Commodity")
    now = datetime.now(timezone.utc)
    base = dict(
        market_id=market.id,
        commodity_id=commodity.id,
        district_id=None,
        variety="Local",
        grade="Medium",
        arrival_date=date(2026, 9, 25),
        min_price=Decimal("100"),
        max_price=Decimal("200"),
        modal_price=Decimal("150"),
        is_anomalous=False,
        anomaly_reason=None,
        upstream_record_id=222,
        retrieved_at=now,
        ingestion_run_id=None,
    )
    inserted, updated, skipped = agri_repo.upsert_observations_batch(db, [base])
    db.commit()
    assert (inserted, updated, skipped) == (1, 0, 0)

    changed = dict(base, modal_price=Decimal("175"))
    inserted2, updated2, skipped2 = agri_repo.upsert_observations_batch(db, [changed])
    db.commit()
    assert (inserted2, updated2, skipped2) == (0, 1, 0)

    stored = agri_repo.find_observation(
        db, market_id=market.id, commodity_id=commodity.id, variety="Local", grade="Medium",
        arrival_date=date(2026, 9, 25),
    )
    assert stored.modal_price == Decimal("175")


# ---------------------------------------------------------------------------
# Ingestion run tracking
# ---------------------------------------------------------------------------

def test_ingestion_run_lifecycle(db):
    started = datetime.now(timezone.utc)
    run = agri_repo.create_ingestion_run(db, started_at=started)
    assert run.status == IngestionStatus.running
    assert run.id is not None

    finalized = agri_repo.finalize_ingestion_run(
        db,
        run,
        completed_at=datetime.now(timezone.utc),
        status=IngestionStatus.succeeded,
        records_fetched=10,
        records_inserted=8,
        records_updated=1,
        records_skipped=1,
        anomalous_records=0,
        failed_requests=0,
        markets_attempted=2,
        markets_failed=0,
        source_latest_observation_date=date(2026, 9, 24),
        error_summary=None,
    )
    reloaded = agri_repo.get_ingestion_run(db, run.id)
    assert reloaded.status == IngestionStatus.succeeded
    assert reloaded.records_inserted == 8
    assert reloaded.source_latest_observation_date == date(2026, 9, 24)


# ---------------------------------------------------------------------------
# End-to-end ingest_records: idempotency, anomaly preservation, date separation
# ---------------------------------------------------------------------------

def _sample_raw_records() -> list[dict]:
    """Synthetic fixtures shaped like real verified upstream records — not
    real agricultural data, never inserted into production."""
    return [
        {
            "id": 1001, "state": "Karnataka", "district": "Mysuru", "market": "Fixture APMC",
            "commodity": "Onion", "variety": "Local", "grade": "Medium",
            "arrival_date": "2026-09-20", "min_price": 1000, "max_price": 1500, "modal_price": 1200,
            "fetched_at": "2026-09-20T10:00:00+00:00",
        },
        {
            "id": 1002, "state": "Karnataka", "district": "Mysuru", "market": "Fixture APMC",
            "commodity": "Onion", "variety": "Local", "grade": "Medium",
            # Same market/commodity/variety/grade, DIFFERENT date — must stay separate.
            "arrival_date": "2026-09-21", "min_price": 1100, "max_price": 1600, "modal_price": 1300,
            "fetched_at": "2026-09-21T10:00:00+00:00",
        },
        {
            # Deliberately anomalous: min > max. Must be stored, not dropped or corrected.
            "id": 1003, "state": "Karnataka", "district": "Mysuru", "market": "Fixture APMC",
            "commodity": "Brinjal", "variety": "Other", "grade": "Large",
            "arrival_date": "2026-09-20", "min_price": 3000, "max_price": 2500, "modal_price": 2000,
            "fetched_at": "2026-09-20T10:00:00+00:00",
        },
    ]


def test_ingest_records_end_to_end_idempotent_anomaly_and_date_separation(db):
    records = _sample_raw_records()

    first_counters = RunCounters()
    ingest_records(db, None, records, first_counters)
    assert first_counters.records_fetched == 3
    assert first_counters.records_inserted == 3
    assert first_counters.records_updated == 0
    assert first_counters.anomalous_records == 1

    rows_after_first = db.execute(
        select(AgriPriceObservation).join(AgriPriceObservation.market).where(
            AgriPriceObservation.market.has(name="Fixture APMC")
        )
    ).scalars().all()
    assert len(rows_after_first) == 3

    # Re-run with the IDENTICAL records — must not create duplicates.
    second_counters = RunCounters()
    ingest_records(db, None, records, second_counters)
    assert second_counters.records_inserted == 0
    assert second_counters.records_updated == 0
    assert second_counters.records_skipped == 3

    rows_after_second = db.execute(
        select(AgriPriceObservation).join(AgriPriceObservation.market).where(
            AgriPriceObservation.market.has(name="Fixture APMC")
        )
    ).scalars().all()
    assert len(rows_after_second) == 3  # unchanged — no duplicates

    # Different arrival_date must remain a separate row, not collapsed.
    dates = {row.arrival_date for row in rows_after_second}
    assert dates == {date(2026, 9, 20), date(2026, 9, 21)}

    # The anomalous record kept its original (unmodified) values.
    anomalous = [r for r in rows_after_second if r.is_anomalous]
    assert len(anomalous) == 1
    assert anomalous[0].anomaly_reason == "min_price_gt_max_price"
    assert anomalous[0].min_price == Decimal("3000")
    assert anomalous[0].max_price == Decimal("2500")  # unchanged — not corrected to be >= min


# ---------------------------------------------------------------------------
# Admin endpoint gating — must never be callable without admin auth. Does
# NOT trigger a real crawl: the auth/role dependency short-circuits before
# the ingestion service is ever invoked.
# ---------------------------------------------------------------------------

def test_trigger_ingestion_requires_auth(client):
    response = client.post("/agri/admin/ingest")
    assert response.status_code == 401


def test_trigger_ingestion_requires_admin_role(client, make_user):
    user = make_user()
    response = client.post("/agri/admin/ingest", headers=user["headers"])
    assert response.status_code == 403


# ---------------------------------------------------------------------------
# Phase 6C — HTTP response classification (pure functions, no network).
# Never treat an error as a successful empty dataset.
# ---------------------------------------------------------------------------

def _resp(status_code, json_body=None, raw_body=None, headers=None):
    content = raw_body if raw_body is not None else json.dumps(json_body).encode()
    return httpx.Response(status_code, content=content, headers=headers or {}, request=httpx.Request("GET", "http://test"))


def test_classify_ok_with_records():
    r = _classify_http_response(_resp(200, {"success": True, "data": [{"id": 1}]}))
    assert r.outcome == FetchOutcome.ok
    assert len(r.records) == 1


def test_classify_ok_empty_is_distinct_from_error():
    r = _classify_http_response(_resp(200, {"success": True, "data": []}))
    assert r.outcome == FetchOutcome.ok_empty
    assert r.records == []


def test_classify_rate_limited_with_retry_after():
    r = _classify_http_response(_resp(429, {"success": False, "error": "rate limited"}, headers={"Retry-After": "5"}))
    assert r.outcome == FetchOutcome.rate_limited
    assert r.retry_after == 5.0


def test_classify_server_error():
    r = _classify_http_response(_resp(503, {"success": False}))
    assert r.outcome == FetchOutcome.server_error


def test_classify_client_error_not_rate_limit():
    r = _classify_http_response(_resp(400, {"success": False, "error": "MISSING_PARAM"}))
    assert r.outcome == FetchOutcome.client_error


def test_classify_invalid_json_is_not_treated_as_empty_success():
    r = _classify_http_response(_resp(200, raw_body=b"not json"))
    assert r.outcome == FetchOutcome.invalid_response
    assert r.records == []


def test_classify_missing_success_key_is_invalid_not_empty():
    r = _classify_http_response(_resp(200, {"data": []}))
    assert r.outcome == FetchOutcome.invalid_response


def test_classify_success_false_is_invalid_not_empty():
    r = _classify_http_response(_resp(200, {"success": False, "error": {"code": "X"}}))
    assert r.outcome == FetchOutcome.invalid_response


def test_parse_retry_after_variants():
    assert _parse_retry_after("5") == 5.0
    assert _parse_retry_after(None) is None
    assert _parse_retry_after("not-a-number") is None


# ---------------------------------------------------------------------------
# Phase 6C — _http_get: retries, categorized failures, rate-limit handling.
# All via httpx.MockTransport — no real network.
# ---------------------------------------------------------------------------

def test_http_get_retries_5xx_then_succeeds():
    calls = {"n": 0}

    def handler(request):
        calls["n"] += 1
        if calls["n"] < 3:
            return _resp(503, {"success": False})
        return _resp(200, {"success": True, "data": [{"id": 1}]})

    client = httpx.Client(base_url="http://test", transport=httpx.MockTransport(handler))
    counters = RunCounters()
    result = _http_get(client, "/v1/prices", {}, counters)
    assert result.outcome == FetchOutcome.ok
    assert counters.failed_requests_5xx == 2
    assert calls["n"] == 3


def test_http_get_timeout_is_categorized_not_treated_as_empty():
    def handler(request):
        raise httpx.ReadTimeout("simulated timeout")

    client = httpx.Client(base_url="http://test", transport=httpx.MockTransport(handler))
    counters = RunCounters()
    result = _http_get(client, "/v1/prices", {}, counters)
    assert result.outcome == FetchOutcome.timeout
    assert result.records == []
    assert counters.failed_requests_timeout == 3  # exhausted all MAX_ATTEMPTS retries
    assert counters.failed_requests_429 == 0
    assert counters.failed_requests_5xx == 0


def test_http_get_rate_limit_with_short_retry_after_retries_and_succeeds():
    calls = {"n": 0}

    def handler(request):
        calls["n"] += 1
        if calls["n"] == 1:
            return _resp(429, {"success": False}, headers={"Retry-After": "0"})
        return _resp(200, {"success": True, "data": [{"id": 1}]})

    client = httpx.Client(base_url="http://test", transport=httpx.MockTransport(handler))
    counters = RunCounters()
    result = _http_get(client, "/v1/prices", {}, counters)
    assert result.outcome == FetchOutcome.ok
    assert counters.failed_requests_429 == 1
    assert counters.rate_limit_stop is False


def test_http_get_rate_limit_with_long_retry_after_stops_cleanly():
    def handler(request):
        return _resp(429, {"success": False}, headers={"Retry-After": "9999"})

    client = httpx.Client(base_url="http://test", transport=httpx.MockTransport(handler))
    counters = RunCounters()
    result = _http_get(client, "/v1/prices", {}, counters)
    assert result.outcome == FetchOutcome.rate_limited
    assert counters.rate_limit_stop is True
    # A subsequent call must not attempt a request at all — it's a clean stop.
    result2 = _http_get(client, "/v1/prices", {}, counters)
    assert result2.outcome == FetchOutcome.budget_exhausted


def test_http_get_client_error_is_not_retried():
    calls = {"n": 0}

    def handler(request):
        calls["n"] += 1
        return _resp(400, {"success": False, "error": "bad param"})

    client = httpx.Client(base_url="http://test", transport=httpx.MockTransport(handler))
    counters = RunCounters()
    result = _http_get(client, "/v1/prices", {}, counters)
    assert result.outcome == FetchOutcome.client_error
    assert calls["n"] == 1  # not retried


def test_http_get_respects_request_budget():
    def handler(request):
        return _resp(200, {"success": True, "data": [{"id": 1}]})

    client = httpx.Client(base_url="http://test", transport=httpx.MockTransport(handler))
    counters = RunCounters()
    counters.total_requests = 90  # at the budget already
    result = _http_get(client, "/v1/prices", {}, counters)
    assert result.outcome == FetchOutcome.budget_exhausted
    assert counters.budget_exhausted is True


# ---------------------------------------------------------------------------
# Phase 6C — natural-key scenarios explicitly requested for re-verification.
# ---------------------------------------------------------------------------

def _obs_row(market_id, commodity_id, **overrides):
    base = dict(
        market_id=market_id, commodity_id=commodity_id, district_id=None,
        variety="Local", grade="Medium", arrival_date=date(2026, 9, 24),
        min_price=Decimal("100"), max_price=Decimal("200"), modal_price=Decimal("150"),
        is_anomalous=False, anomaly_reason=None, upstream_record_id=1,
        retrieved_at=datetime.now(timezone.utc), ingestion_run_id=None,
    )
    base.update(overrides)
    return base


def test_natural_key_same_date_different_variety_not_merged(db):
    market = agri_repo.get_or_create_market(db, "NK Variety Market", None)
    commodity = agri_repo.get_or_create_commodity(db, "NK Variety Commodity")
    row_a = _obs_row(market.id, commodity.id, variety="Puna")
    row_b = _obs_row(market.id, commodity.id, variety="Local")

    inserted, updated, unchanged = agri_repo.upsert_observations_batch(db, [row_a, row_b])
    db.commit()
    assert (inserted, updated, unchanged) == (2, 0, 0)

    rows = db.execute(
        select(AgriPriceObservation).where(
            AgriPriceObservation.market_id == market.id, AgriPriceObservation.commodity_id == commodity.id,
        )
    ).scalars().all()
    assert {r.variety for r in rows} == {"Puna", "Local"}


def test_natural_key_same_date_different_grade_not_merged(db):
    market = agri_repo.get_or_create_market(db, "NK Grade Market", None)
    commodity = agri_repo.get_or_create_commodity(db, "NK Grade Commodity")
    row_a = _obs_row(market.id, commodity.id, grade="FAQ")
    row_b = _obs_row(market.id, commodity.id, grade="Non-FAQ")

    inserted, updated, unchanged = agri_repo.upsert_observations_batch(db, [row_a, row_b])
    db.commit()
    assert (inserted, updated, unchanged) == (2, 0, 0)

    rows = db.execute(
        select(AgriPriceObservation).where(
            AgriPriceObservation.market_id == market.id, AgriPriceObservation.commodity_id == commodity.id,
        )
    ).scalars().all()
    assert {r.grade for r in rows} == {"FAQ", "Non-FAQ"}


def test_natural_key_different_dates_same_everything_else_not_merged(db):
    market = agri_repo.get_or_create_market(db, "NK Date Market", None)
    commodity = agri_repo.get_or_create_commodity(db, "NK Date Commodity")
    row_a = _obs_row(market.id, commodity.id, arrival_date=date(2026, 9, 1))
    row_b = _obs_row(market.id, commodity.id, arrival_date=date(2026, 9, 2))

    inserted, updated, unchanged = agri_repo.upsert_observations_batch(db, [row_a, row_b])
    db.commit()
    assert (inserted, updated, unchanged) == (2, 0, 0)

    rows = db.execute(
        select(AgriPriceObservation).where(
            AgriPriceObservation.market_id == market.id, AgriPriceObservation.commodity_id == commodity.id,
        )
    ).scalars().all()
    assert {r.arrival_date for r in rows} == {date(2026, 9, 1), date(2026, 9, 2)}


def test_natural_key_identical_fetch_twice_no_duplicate(db):
    market = agri_repo.get_or_create_market(db, "NK Identical Market", None)
    commodity = agri_repo.get_or_create_commodity(db, "NK Identical Commodity")
    row = _obs_row(market.id, commodity.id)

    agri_repo.upsert_observations_batch(db, [row])
    db.commit()
    inserted2, updated2, unchanged2 = agri_repo.upsert_observations_batch(db, [row])
    db.commit()
    assert (inserted2, updated2, unchanged2) == (0, 0, 1)


def test_natural_key_genuine_price_change_updates_not_duplicates(db):
    market = agri_repo.get_or_create_market(db, "NK Change Market", None)
    commodity = agri_repo.get_or_create_commodity(db, "NK Change Commodity")
    row = _obs_row(market.id, commodity.id, modal_price=Decimal("150"))
    agri_repo.upsert_observations_batch(db, [row])
    db.commit()

    changed = _obs_row(market.id, commodity.id, modal_price=Decimal("160"))
    inserted, updated, unchanged = agri_repo.upsert_observations_batch(db, [changed])
    db.commit()
    assert (inserted, updated, unchanged) == (0, 1, 0)

    rows = db.execute(
        select(AgriPriceObservation).where(
            AgriPriceObservation.market_id == market.id, AgriPriceObservation.commodity_id == commodity.id,
        )
    ).scalars().all()
    assert len(rows) == 1  # updated in place, not duplicated
    assert rows[0].modal_price == Decimal("160")


# ---------------------------------------------------------------------------
# Phase 6C — checkpoint/resume: a market already marked 'completed' must be
# skipped on a later crawl, saving budget, without ever re-requesting it.
# ---------------------------------------------------------------------------

def test_crawl_checkpoints_completed_market_and_skips_it_on_resume(db):
    run = agri_repo.create_ingestion_run(db, started_at=datetime.now(timezone.utc))
    market_name = "Checkpoint Test Market"
    requested_paths = []

    def handler(request):
        requested_paths.append(dict(request.url.params))
        params = dict(request.url.params)
        if params.get("limit") == "1000" and "market" not in params and "commodity" not in params:
            # /v1/markets catalog call
            return _resp(200, {"success": True, "data": [{"market": market_name, "district": "Testistan"}]})
        # Any /v1/prices call — under the cap, single record.
        return _resp(200, {"success": True, "data": [
            {"id": 1, "state": "Karnataka", "district": "Testistan", "market": market_name,
             "commodity": "TestCrop", "variety": "Local", "grade": "Local",
             "arrival_date": "2026-09-24", "min_price": 100, "max_price": 200, "modal_price": 150,
             "fetched_at": "2026-09-24T00:00:00+00:00"},
        ]})

    client = httpx.Client(base_url="http://test", transport=httpx.MockTransport(handler))
    counters = RunCounters()
    records = crawl_karnataka(client, counters, db, run.id)
    assert len(records) >= 1

    checkpoint = agri_repo.get_or_create_crawl_status(db, market_name)
    assert checkpoint.status == CrawlStatus.completed

    # Resume: a second crawl must skip this market entirely — simulate by
    # having the handler raise if /v1/prices is ever called with this
    # exact market name again (only the catalog/broad-sample calls, which
    # are always made, are allowed through).
    call_count_before = len(requested_paths)

    def strict_handler(request):
        params = dict(request.url.params)
        if params.get("market") == market_name:
            raise AssertionError("checkpointed-complete market was re-requested — resume is broken")
        return handler(request)

    client2 = httpx.Client(base_url="http://test", transport=httpx.MockTransport(strict_handler))
    run2 = agri_repo.create_ingestion_run(db, started_at=datetime.now(timezone.utc))
    counters2 = RunCounters()
    crawl_karnataka(client2, counters2, db, run2.id)
    # No assertion error raised means the market was correctly skipped.


# ---------------------------------------------------------------------------
# Phase 6F — root cause fix: a partially-subdivided market must resume from
# where it left off, not re-fetch already-covered commodities every run.
# ---------------------------------------------------------------------------

def _price_resp(records):
    return _resp(200, {"success": True, "data": records})


def _commodity_record(market, commodity):
    return {
        "id": 1, "state": "Karnataka", "district": "Testistan", "market": market,
        "commodity": commodity, "variety": "Local", "grade": "Local",
        "arrival_date": "2026-09-24", "min_price": 100, "max_price": 200, "modal_price": 150,
        "fetched_at": "2026-09-24T00:00:00+00:00",
    }


def test_subdivide_by_commodity_skips_already_checkpointed_commodities(db):
    market_name = "Resume Test Market"
    agri_repo.mark_commodity_subdivided(db, market_name, "Onion")
    agri_repo.mark_commodity_subdivided(db, market_name, "Tomato")

    requested_commodities = []

    def handler(request):
        params = dict(request.url.params)
        commodity = params.get("commodity")
        if commodity in ("Onion", "Tomato"):
            raise AssertionError(f"'{commodity}' was already checkpointed and should not be re-requested")
        requested_commodities.append(commodity)
        return _price_resp([_commodity_record(market_name, commodity)])

    client = httpx.Client(base_url="http://test", transport=httpx.MockTransport(handler))
    counters = RunCounters()
    extra, fully = _subdivide_by_commodity(client, db, market_name, ["Onion", "Tomato", "Brinjal"], counters)

    assert requested_commodities == ["Brinjal"]  # only the NOT-yet-done one was fetched
    assert fully is True
    assert len(extra) == 1

    done = agri_repo.get_subdivided_commodities(db, market_name)
    assert done == {"Onion", "Tomato", "Brinjal"}


def test_subdivide_by_commodity_checkpoints_progress_before_rate_limit_stop(db):
    market_name = "Interrupted Market"
    calls = {"n": 0}

    def handler(request):
        calls["n"] += 1
        params = dict(request.url.params)
        commodity = params.get("commodity")
        if commodity == "Beans":
            return _resp(429, {"success": False}, headers={"Retry-After": "9999"})
        return _price_resp([_commodity_record(market_name, commodity)])

    client = httpx.Client(base_url="http://test", transport=httpx.MockTransport(handler))
    counters = RunCounters()
    extra, fully = _subdivide_by_commodity(client, db, market_name, ["Alasande", "Beans", "Cabbage"], counters)

    assert fully is False
    assert counters.rate_limit_stop is True
    # "Alasande" succeeded before the stop and must be checkpointed even
    # though the overall subdivision didn't finish.
    done = agri_repo.get_subdivided_commodities(db, market_name)
    assert done == {"Alasande"}

    # A second call (simulating the next resumed run) must not re-request
    # "Alasande" — only the genuinely-remaining commodities.
    requested_second_time = []

    def handler2(request):
        params = dict(request.url.params)
        commodity = params.get("commodity")
        if commodity == "Alasande":
            raise AssertionError("already-checkpointed commodity was re-requested on resume")
        requested_second_time.append(commodity)
        return _price_resp([_commodity_record(market_name, commodity)])

    client2 = httpx.Client(base_url="http://test", transport=httpx.MockTransport(handler2))
    counters2 = RunCounters()
    _subdivide_by_commodity(client2, db, market_name, ["Alasande", "Beans", "Cabbage"], counters2)
    assert set(requested_second_time) == {"Beans", "Cabbage"}


def test_crawl_prioritizes_untouched_markets_over_in_progress_partial_market(db):
    """Root cause (Phase 6E/6F): an expensive 'partial' market positioned
    early in alphabetical order was starving every market after it of
    budget, run after run. A fresh/untouched market must now be attempted
    before a market that already has commodity-subdivision progress
    invested, regardless of alphabetical order."""
    # "Alpha APMC" sorts first alphabetically but already has subdivision
    # progress invested (simulating Bengaluru APMC's situation).
    agri_repo.update_crawl_status(db, "Alpha APMC", status=CrawlStatus.partial, notes="capped, in progress")
    agri_repo.mark_commodity_subdivided(db, "Alpha APMC", "SomeCommodity")

    market_query_order = []

    def handler(request):
        params = dict(request.url.params)
        if "market" not in params and "commodity" not in params and params.get("limit") == "1000":
            return _resp(200, {"success": True, "data": [
                {"market": "Alpha APMC", "district": "Testistan"},
                {"market": "Zebra APMC", "district": "Testistan"},
            ]})
        if "market" not in params:  # broad sample query
            return _price_resp([])
        market_query_order.append(params["market"])
        if params["market"] == "Alpha APMC" and "commodity" not in params:
            # Still capped on the base fetch (200 records, only 2 distinct
            # commodities repeated) — would trigger subdivision again if
            # reached, but cheaply, since the point of this test is the
            # ORDER markets are attempted in, not fully resolving Alpha.
            return _price_resp([
                _commodity_record("Alpha APMC", "CommodityA" if i % 2 == 0 else "CommodityB")
                for i in range(PAGE_CAP)
            ])
        # "Zebra APMC" (and any Alpha subdivision call) resolves cheaply.
        return _price_resp([_commodity_record(params["market"], "OnlyCommodity")])

    client = httpx.Client(base_url="http://test", transport=httpx.MockTransport(handler))
    counters = RunCounters()
    run = agri_repo.create_ingestion_run(db, started_at=datetime.now(timezone.utc))
    crawl_karnataka(client, counters, db, run.id)

    assert "Zebra APMC" in market_query_order
    assert "Alpha APMC" in market_query_order
    assert market_query_order.index("Zebra APMC") < market_query_order.index("Alpha APMC"), (
        "the untouched market should be attempted before the already-in-progress partial market, "
        f"but the actual query order was {market_query_order}"
    )


# ---------------------------------------------------------------------------
# Phase 6M — concurrency guard: two overlapping runs must not both hit the
# upstream rate limit independently, and a crashed run must not block
# ingestion forever.
# ---------------------------------------------------------------------------

def _empty_catalog_handler(request):
    params = dict(request.url.params)
    if params.get("limit") == "1000":
        return _resp(200, {"success": True, "data": []})
    return _resp(200, {"success": True, "data": []})


def test_run_ingestion_refuses_when_another_run_is_genuinely_in_progress(db):
    agri_repo.create_ingestion_run(db, started_at=datetime.now(timezone.utc))
    client_transport = httpx.MockTransport(_empty_catalog_handler)

    try:
        run_ingestion(db, base_url="http://test", transport=client_transport)
        assert False, "expected ConflictError"
    except ConflictError as exc:
        assert "already in progress" in str(exc)


def test_run_ingestion_proceeds_when_running_row_is_stale(db):
    stale_start = datetime.now(timezone.utc) - timedelta(minutes=45)
    stale_run = agri_repo.create_ingestion_run(db, started_at=stale_start)

    client_transport = httpx.MockTransport(_empty_catalog_handler)
    new_run = run_ingestion(db, base_url="http://test", transport=client_transport)

    assert new_run.id != stale_run.id
    reloaded_stale = agri_repo.get_ingestion_run(db, stale_run.id)
    assert reloaded_stale.status == IngestionStatus.failed
    assert "abandoned by a crashed process" in reloaded_stale.error_summary
