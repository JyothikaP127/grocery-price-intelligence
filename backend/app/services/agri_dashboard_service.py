from datetime import date, datetime, timedelta, timezone

from sqlalchemy.orm import Session

from app.models.agri_ingestion_run import AgriIngestionRun, IngestionStatus
from app.repositories import agri_query_repo

SOURCE_NAME = "Mandi Price API (community, data ultimately from data.gov.in)"
STALE_AFTER_DAYS = 3  # matches the upstream community API's own "fresher than 3 days" framing

# Mirrors agri_ingestion_service.STALE_RUNNING_AFTER_MINUTES — a 'running'
# row older than this is a crashed process, not a genuine in-progress run.
# Duplicated here (rather than imported) to keep the read-only dashboard
# path free of any dependency on the write-side ingestion module.
STALE_RUNNING_AFTER_MINUTES = 30


def _derive_ingestion_state(run: AgriIngestionRun | None, *, now: datetime) -> dict:
    """Pure function (no DB access) so every branch is unit-testable without
    depending on the shared test database's accumulated state. Production
    must never claim "partial coverage due to rate limiting" or "in
    progress" unless a real ingestion-run record actually supports it —
    this is the one place that decision gets made, from real run data only.
    """
    if run is None:
        return {
            "ingestion_state": "not_initialized",
            "last_ingestion_started_at": None,
            "last_ingestion_completed_at": None,
            "last_ingestion_error": None,
            "rate_limited_during_last_run": False,
        }

    state = run.status.value
    if run.status == IngestionStatus.running and (now - run.started_at) > timedelta(minutes=STALE_RUNNING_AFTER_MINUTES):
        # Abandoned by a crashed process. The write path (agri_ingestion_
        # service) only reclassifies this to `failed` the next time someone
        # actually triggers ingestion — this read-only dashboard must not
        # wait for that to tell the truth in the meantime.
        state = "failed"

    return {
        "ingestion_state": state,
        "last_ingestion_started_at": run.started_at,
        "last_ingestion_completed_at": run.completed_at,
        # error_summary doubles as a verbose operational log for every run
        # (including succeeded/partial ones — see agri_ingestion_service),
        # not just genuine failures. Only surface it on this public endpoint
        # when the state is actually "failed" — otherwise this field would
        # leak large crawl-diagnostics text on the common, non-error path.
        "last_ingestion_error": run.error_summary if state == "failed" else None,
        "rate_limited_during_last_run": run.failed_requests_429 > 0,
    }


def get_summary(db: Session) -> dict:
    # Fetch the latest run once and pass its markets_discovered through,
    # rather than letting dashboard_counts() query agri_ingestion_runs again
    # for the same row just to read one column.
    run = agri_query_repo.latest_ingestion_run(db)
    counts = agri_query_repo.dashboard_counts(
        db, markets_discovered=run.markets_discovered if run else None
    )
    counts.update(_derive_ingestion_state(run, now=datetime.now(timezone.utc)))
    return counts


def get_freshness(db: Session) -> dict:
    latest = agri_query_repo.latest_observation_date(db)
    last_run = agri_query_repo.last_ingestion_completed_at(db)

    days_since: int | None = None
    is_stale = True
    if latest is not None:
        days_since = (date.today() - latest).days
        is_stale = days_since > STALE_AFTER_DAYS

    return {
        "latest_observation_date": latest,
        "last_ingestion_completed_at": last_run,
        "days_since_latest_observation": days_since,
        "source_name": SOURCE_NAME,
        "is_stale": is_stale,
    }
