import json
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.orm import Session

from app.models.agri_commodity import AgriCommodity
from app.models.agri_district import AgriDistrict
from app.models.agri_ingestion_run import AgriIngestionRun, IngestionStatus
from app.models.agri_market import AgriMarket
from app.models.agri_market_crawl_status import AgriMarketCrawlStatus, CrawlStatus
from app.models.agri_price_observation import AgriPriceObservation

# get_or_create_* commit immediately (one DB round trip per call) — these
# are called a small, bounded number of times per run (once per distinct
# district/market/commodity name, cached after that by the caller), so the
# overhead is negligible.
#
# upsert_observations_batch is deliberately NOT a per-row SELECT+INSERT/
# UPDATE+COMMIT: an earlier version did exactly that, and a real Phase 6B
# ingestion run measured it at only ~8 markets committed in 50 minutes —
# projected to take hours for a full Karnataka crawl. It's replaced with one
# native Postgres INSERT ... ON CONFLICT statement per batch (hundreds of
# rows in a single round trip), with the ingestion service committing once
# per batch rather than once per record.
_UPDATE_COLUMNS = [
    "min_price", "max_price", "modal_price", "is_anomalous", "anomaly_reason",
    "upstream_record_id", "retrieved_at", "ingestion_run_id", "district_id",
]


def get_or_create_district(db: Session, name: str) -> AgriDistrict:
    existing = db.execute(select(AgriDistrict).where(AgriDistrict.name == name)).scalar_one_or_none()
    if existing is not None:
        return existing
    district = AgriDistrict(name=name)
    db.add(district)
    db.commit()
    db.refresh(district)
    return district


def get_or_create_market(db: Session, name: str, district_id: int | None) -> AgriMarket:
    existing = db.execute(select(AgriMarket).where(AgriMarket.name == name)).scalar_one_or_none()
    if existing is not None:
        if district_id is not None and existing.district_id is None:
            existing.district_id = district_id
            db.add(existing)
            db.commit()
            db.refresh(existing)
        return existing
    market = AgriMarket(name=name, district_id=district_id)
    db.add(market)
    db.commit()
    db.refresh(market)
    return market


def get_or_create_commodity(db: Session, name: str) -> AgriCommodity:
    existing = db.execute(select(AgriCommodity).where(AgriCommodity.name == name)).scalar_one_or_none()
    if existing is not None:
        return existing
    commodity = AgriCommodity(name=name)
    db.add(commodity)
    db.commit()
    db.refresh(commodity)
    return commodity


def find_observation(
    db: Session, *, market_id: int, commodity_id: int, variety: str, grade: str, arrival_date: date
) -> AgriPriceObservation | None:
    stmt = select(AgriPriceObservation).where(
        AgriPriceObservation.market_id == market_id,
        AgriPriceObservation.commodity_id == commodity_id,
        AgriPriceObservation.variety == variety,
        AgriPriceObservation.grade == grade,
        AgriPriceObservation.arrival_date == arrival_date,
    )
    return db.execute(stmt).scalar_one_or_none()


def upsert_observations_batch(db: Session, rows: list[dict]) -> tuple[int, int, int]:
    """Bulk-upsert a batch of observation dicts in a single statement.

    Each dict must have the AgriPriceObservation column values: market_id,
    commodity_id, district_id, variety, grade, arrival_date, min_price,
    max_price, modal_price, is_anomalous, anomaly_reason, upstream_record_id,
    retrieved_at, ingestion_run_id.

    On a natural-key conflict, only updates if a price/anomaly field
    actually differs (the WHERE clause) — an identical re-fetch updates
    nothing and is reported as "skipped", which is what makes re-running
    ingestion idempotent. Never commits — caller controls transaction
    boundaries. Returns (inserted_count, updated_count, skipped_count).
    """
    if not rows:
        return 0, 0, 0

    stmt = pg_insert(AgriPriceObservation).values(rows)
    excluded = stmt.excluded
    set_ = {col: getattr(excluded, col) for col in _UPDATE_COLUMNS}
    set_["updated_at"] = func.now()

    stmt = stmt.on_conflict_do_update(
        constraint="uq_agri_observation_natural_key",
        set_=set_,
        where=(
            AgriPriceObservation.min_price.is_distinct_from(excluded.min_price)
            | AgriPriceObservation.max_price.is_distinct_from(excluded.max_price)
            | AgriPriceObservation.modal_price.is_distinct_from(excluded.modal_price)
            | AgriPriceObservation.is_anomalous.is_distinct_from(excluded.is_anomalous)
            | AgriPriceObservation.anomaly_reason.is_distinct_from(excluded.anomaly_reason)
        ),
    ).returning(AgriPriceObservation.created_at, AgriPriceObservation.updated_at)

    result = db.execute(stmt)
    # A conflict blocked by the WHERE clause (nothing actually changed)
    # returns no row at all — only genuine inserts and genuine updates do.
    returned = result.fetchall()
    inserted = sum(1 for r in returned if r.created_at == r.updated_at)
    updated = len(returned) - inserted
    skipped = len(rows) - len(returned)
    return inserted, updated, skipped


def create_ingestion_run(db: Session, *, started_at: datetime) -> AgriIngestionRun:
    run = AgriIngestionRun(started_at=started_at, status=IngestionStatus.running)
    db.add(run)
    db.commit()
    db.refresh(run)
    return run


def finalize_ingestion_run(db: Session, run: AgriIngestionRun, **fields) -> AgriIngestionRun:
    for key, value in fields.items():
        setattr(run, key, value)
    db.add(run)
    db.commit()
    db.refresh(run)
    return run


def get_ingestion_run(db: Session, run_id: int) -> AgriIngestionRun | None:
    return db.get(AgriIngestionRun, run_id)


def get_active_running_run(db: Session) -> AgriIngestionRun | None:
    """Phase 6M: the most recent run still marked 'running', if any — used
    to prevent two overlapping crawls from racing against the same
    upstream rate limit (the admin endpoint could otherwise be triggered
    twice concurrently)."""
    stmt = (
        select(AgriIngestionRun)
        .where(AgriIngestionRun.status == IngestionStatus.running)
        .order_by(AgriIngestionRun.id.desc())
    )
    return db.execute(stmt).scalars().first()


# --- Crawl checkpoints (Phase 6C) -----------------------------------------
# Keyed by exact market name, not a FK to agri_markets — a market can be
# checkpointed "pending" before any observation row for it exists yet.

def get_or_create_crawl_status(db: Session, market_name: str) -> AgriMarketCrawlStatus:
    existing = db.execute(
        select(AgriMarketCrawlStatus).where(AgriMarketCrawlStatus.market_name == market_name)
    ).scalar_one_or_none()
    if existing is not None:
        return existing
    row = AgriMarketCrawlStatus(market_name=market_name, status=CrawlStatus.pending)
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


def list_crawl_statuses(db: Session) -> list[AgriMarketCrawlStatus]:
    return list(db.execute(select(AgriMarketCrawlStatus)).scalars().all())


def update_crawl_status(
    db: Session,
    market_name: str,
    *,
    status: CrawlStatus,
    attempted_at: datetime | None = None,
    completed_at: datetime | None = None,
    run_id: int | None = None,
    records_last_seen: int | None = None,
    notes: str | None = None,
) -> AgriMarketCrawlStatus:
    row = get_or_create_crawl_status(db, market_name)
    row.status = status
    if attempted_at is not None:
        row.last_attempted_at = attempted_at
    if completed_at is not None:
        row.last_completed_at = completed_at
    if run_id is not None:
        row.last_run_id = run_id
    if records_last_seen is not None:
        row.records_last_seen = records_last_seen
    if notes is not None:
        row.notes = notes
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


# --- Per-commodity subdivision checkpoint (Phase 6F) ----------------------
# Lets a resumed run skip commodities already fetched for a capped market
# instead of restarting that market's subdivision from the first
# (alphabetically-sorted) commodity every time.

def get_subdivided_commodities(db: Session, market_name: str) -> set[str]:
    row = get_or_create_crawl_status(db, market_name)
    if not row.subdivided_commodities:
        return set()
    try:
        return set(json.loads(row.subdivided_commodities))
    except (ValueError, TypeError):
        return set()


def mark_commodity_subdivided(db: Session, market_name: str, commodity: str) -> None:
    row = get_or_create_crawl_status(db, market_name)
    done = set()
    if row.subdivided_commodities:
        try:
            done = set(json.loads(row.subdivided_commodities))
        except (ValueError, TypeError):
            done = set()
    done.add(commodity)
    row.subdivided_commodities = json.dumps(sorted(done))
    db.add(row)
    db.commit()
