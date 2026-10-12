"""Pure unit tests for agri_dashboard_service._derive_ingestion_state —
deliberately independent of the database (constructs unpersisted
AgriIngestionRun objects directly) because the shared test-session
database (see conftest.py) accumulates ingestion-run rows across the
whole test run, which makes "no ingestion has EVER run" (run is None)
impossible to assert reliably via the API. This is the never-ingested
production state this test module exists to cover.
"""
from datetime import datetime, timedelta, timezone

from app.models.agri_ingestion_run import AgriIngestionRun, IngestionStatus
from app.services.agri_dashboard_service import _derive_ingestion_state

NOW = datetime(2026, 10, 13, 12, 0, 0, tzinfo=timezone.utc)


def _run(**kw):
    # Column `default=` values (e.g. failed_requests_429=0) are applied by
    # SQLAlchemy at flush/INSERT time, not on plain Python construction —
    # these objects are never added to a session, so every column
    # _derive_ingestion_state reads must be passed explicitly here.
    base = dict(status=IngestionStatus.running, started_at=NOW, completed_at=None, error_summary=None, failed_requests_429=0)
    base.update(kw)
    return AgriIngestionRun(**base)


def test_no_run_ever_is_not_initialized():
    result = _derive_ingestion_state(None, now=NOW)
    assert result["ingestion_state"] == "not_initialized"
    assert result["last_ingestion_started_at"] is None
    assert result["last_ingestion_completed_at"] is None
    assert result["last_ingestion_error"] is None
    assert result["rate_limited_during_last_run"] is False


def test_fresh_running_run_is_running():
    run = _run(status=IngestionStatus.running, started_at=NOW - timedelta(minutes=5))
    result = _derive_ingestion_state(run, now=NOW)
    assert result["ingestion_state"] == "running"


def test_running_run_older_than_30_minutes_is_reported_as_failed():
    run = _run(status=IngestionStatus.running, started_at=NOW - timedelta(minutes=45))
    result = _derive_ingestion_state(run, now=NOW)
    assert result["ingestion_state"] == "failed"


def test_running_run_exactly_at_the_30_minute_boundary_is_still_running():
    run = _run(status=IngestionStatus.running, started_at=NOW - timedelta(minutes=30))
    result = _derive_ingestion_state(run, now=NOW)
    assert result["ingestion_state"] == "running"


def test_succeeded_run_is_succeeded():
    run = _run(status=IngestionStatus.succeeded, started_at=NOW - timedelta(hours=1), completed_at=NOW)
    result = _derive_ingestion_state(run, now=NOW)
    assert result["ingestion_state"] == "succeeded"
    assert result["last_ingestion_completed_at"] == NOW


def test_partial_run_is_partial():
    run = _run(status=IngestionStatus.partial, started_at=NOW - timedelta(hours=1), completed_at=NOW)
    result = _derive_ingestion_state(run, now=NOW)
    assert result["ingestion_state"] == "partial"


def test_failed_run_reports_its_error_summary():
    run = _run(
        status=IngestionStatus.failed, started_at=NOW - timedelta(hours=1), completed_at=NOW,
        error_summary="network unreachable",
    )
    result = _derive_ingestion_state(run, now=NOW)
    assert result["ingestion_state"] == "failed"
    assert result["last_ingestion_error"] == "network unreachable"


def test_rate_limited_flag_true_only_when_429s_recorded():
    rate_limited_run = _run(status=IngestionStatus.partial, failed_requests_429=3)
    clean_run = _run(status=IngestionStatus.partial, failed_requests_429=0)
    assert _derive_ingestion_state(rate_limited_run, now=NOW)["rate_limited_during_last_run"] is True
    assert _derive_ingestion_state(clean_run, now=NOW)["rate_limited_during_last_run"] is False
