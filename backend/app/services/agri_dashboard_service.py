from datetime import date

from sqlalchemy.orm import Session

from app.repositories import agri_query_repo

SOURCE_NAME = "Mandi Price API (community, data ultimately from data.gov.in)"
STALE_AFTER_DAYS = 3  # matches the upstream community API's own "fresher than 3 days" framing


def get_summary(db: Session) -> dict:
    return agri_query_repo.dashboard_counts(db)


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
