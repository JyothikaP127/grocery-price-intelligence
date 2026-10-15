from datetime import date

from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from app.models.agri_commodity import AgriCommodity
from app.models.agri_district import AgriDistrict
from app.models.agri_ingestion_run import AgriIngestionRun
from app.models.agri_market import AgriMarket
from app.models.agri_market_crawl_status import AgriMarketCrawlStatus, CrawlStatus
from app.models.agri_price_observation import AgriPriceObservation

# Read-only query helpers for the Phase 7A public API. Deliberately
# separate from agri_repo.py (ingestion-side writes) — these never create
# or mutate rows, only query existing data.


def get_district_by_id(db: Session, district_id: int) -> AgriDistrict | None:
    return db.get(AgriDistrict, district_id)


def get_market_by_id(db: Session, market_id: int) -> AgriMarket | None:
    return db.get(AgriMarket, market_id)


def get_commodity_by_id(db: Session, commodity_id: int) -> AgriCommodity | None:
    return db.get(AgriCommodity, commodity_id)


def list_districts(db: Session) -> list[tuple[AgriDistrict, int]]:
    """Districts with at least one observation, plus a distinct-market count."""
    stmt = (
        select(AgriDistrict, func.count(func.distinct(AgriPriceObservation.market_id)))
        .join(AgriPriceObservation, AgriPriceObservation.district_id == AgriDistrict.id)
        .group_by(AgriDistrict.id)
        .order_by(AgriDistrict.name)
    )
    return list(db.execute(stmt).all())


def list_markets(db: Session, *, district_id: int | None = None) -> list[tuple[AgriMarket, str | None]]:
    """Every market has at least one observation by construction (rows are
    only created lazily during ingestion), so no extra existence filter is
    needed. Joined with its crawl checkpoint status, if any."""
    stmt = (
        select(AgriMarket, AgriMarketCrawlStatus.status)
        .options(joinedload(AgriMarket.district))
        .outerjoin(AgriMarketCrawlStatus, AgriMarketCrawlStatus.market_name == AgriMarket.name)
        .order_by(AgriMarket.name)
    )
    if district_id is not None:
        stmt = stmt.where(AgriMarket.district_id == district_id)
    return list(db.execute(stmt).all())


def list_commodities(db: Session, *, search: str | None = None) -> list[tuple[AgriCommodity, int]]:
    stmt = (
        select(AgriCommodity, func.count(func.distinct(AgriPriceObservation.market_id)))
        .join(AgriPriceObservation, AgriPriceObservation.commodity_id == AgriCommodity.id)
        .group_by(AgriCommodity.id)
        .order_by(AgriCommodity.name)
    )
    if search:
        stmt = stmt.where(AgriCommodity.name.ilike(f"%{search}%"))
    return list(db.execute(stmt).all())


def _observation_filters(*, district_id=None, market_id=None, commodity_id=None):
    filters = []
    if district_id is not None:
        filters.append(AgriPriceObservation.district_id == district_id)
    if market_id is not None:
        filters.append(AgriPriceObservation.market_id == market_id)
    if commodity_id is not None:
        filters.append(AgriPriceObservation.commodity_id == commodity_id)
    return filters


def list_latest_prices(
    db: Session,
    *,
    district_id: int | None = None,
    market_id: int | None = None,
    commodity_id: int | None = None,
    limit: int = 50,
    offset: int = 0,
) -> tuple[list[AgriPriceObservation], int]:
    """Observations ordered newest-first. "Latest" here means the browse
    order, not a dedup to one row per commodity/market — a given
    market+commodity+date can have several rows (distinct variety/grade),
    and all are real, distinct observations, so none are collapsed."""
    filters = _observation_filters(district_id=district_id, market_id=market_id, commodity_id=commodity_id)

    count_stmt = select(func.count()).select_from(AgriPriceObservation)
    for f in filters:
        count_stmt = count_stmt.where(f)
    total = db.execute(count_stmt).scalar_one()

    stmt = (
        select(AgriPriceObservation)
        .options(
            joinedload(AgriPriceObservation.market),
            joinedload(AgriPriceObservation.commodity),
            joinedload(AgriPriceObservation.district),
        )
        .order_by(AgriPriceObservation.arrival_date.desc(), AgriPriceObservation.id.desc())
        .offset(offset)
        .limit(limit)
    )
    for f in filters:
        stmt = stmt.where(f)
    rows = list(db.execute(stmt).unique().scalars().all())
    return rows, total


def market_specific_history(
    db: Session, *, market_id: int, commodity_id: int, from_date: date | None, to_date: date | None
) -> list[AgriPriceObservation]:
    stmt = (
        select(AgriPriceObservation)
        .where(AgriPriceObservation.market_id == market_id, AgriPriceObservation.commodity_id == commodity_id)
        .order_by(AgriPriceObservation.arrival_date.asc())
    )
    if from_date is not None:
        stmt = stmt.where(AgriPriceObservation.arrival_date >= from_date)
    if to_date is not None:
        stmt = stmt.where(AgriPriceObservation.arrival_date <= to_date)
    return list(db.execute(stmt).scalars().all())


def state_average_history(
    db: Session, *, commodity_id: int, from_date: date | None, to_date: date | None
) -> list[tuple]:
    """Daily state-wide average across all markets for this commodity,
    computed from our own stored rows — not a real single trade price;
    callers must label it as an average, not an observation."""
    stmt = (
        select(
            AgriPriceObservation.arrival_date,
            func.avg(AgriPriceObservation.min_price),
            func.avg(AgriPriceObservation.max_price),
            func.avg(AgriPriceObservation.modal_price),
            func.count(),
        )
        .where(AgriPriceObservation.commodity_id == commodity_id)
        .group_by(AgriPriceObservation.arrival_date)
        .order_by(AgriPriceObservation.arrival_date.asc())
    )
    if from_date is not None:
        stmt = stmt.where(AgriPriceObservation.arrival_date >= from_date)
    if to_date is not None:
        stmt = stmt.where(AgriPriceObservation.arrival_date <= to_date)
    return list(db.execute(stmt).all())


def latest_date_for_commodity(db: Session, commodity_id: int) -> date | None:
    stmt = select(func.max(AgriPriceObservation.arrival_date)).where(
        AgriPriceObservation.commodity_id == commodity_id
    )
    return db.execute(stmt).scalar_one_or_none()


def latest_date_for_market(db: Session, market_id: int) -> date | None:
    stmt = select(func.max(AgriPriceObservation.arrival_date)).where(
        AgriPriceObservation.market_id == market_id
    )
    return db.execute(stmt).scalar_one_or_none()


def compare_markets_for_commodity(
    db: Session, *, commodity_id: int, arrival_date: date
) -> list[AgriPriceObservation]:
    stmt = (
        select(AgriPriceObservation)
        .options(joinedload(AgriPriceObservation.market))
        .where(
            AgriPriceObservation.commodity_id == commodity_id,
            AgriPriceObservation.arrival_date == arrival_date,
        )
        .order_by(AgriPriceObservation.modal_price.asc())
    )
    return list(db.execute(stmt).unique().scalars().all())


def compare_commodities_for_market(
    db: Session, *, market_id: int, arrival_date: date
) -> list[AgriPriceObservation]:
    stmt = (
        select(AgriPriceObservation)
        .options(joinedload(AgriPriceObservation.commodity))
        .where(
            AgriPriceObservation.market_id == market_id,
            AgriPriceObservation.arrival_date == arrival_date,
        )
        .order_by(AgriPriceObservation.modal_price.asc())
    )
    return list(db.execute(stmt).unique().scalars().all())


def dashboard_counts(db: Session, *, markets_discovered: int | None = None) -> dict:
    """`markets_discovered` is the latest ingestion run's own count (or None
    if no run has ever completed) — callers that already fetched the latest
    run row (e.g. for ingestion-state reporting) should pass its
    `markets_discovered` column here rather than making this function query
    `agri_ingestion_runs` again just for that one value.

    Previously this ran 9 separate round trips (one per metric). All of the
    agri_price_observations metrics share the same FROM clause and differ
    only in which aggregate/filter is applied, so Postgres can compute them
    in a single table scan via conditional aggregation (`FILTER (WHERE ..)`)
    instead of 6 separate scans; same for the two agri_market_crawl_status
    counts. That's now 2 round trips here, down from 7 — the remaining
    `agri_ingestion_runs` lookup moved to the caller (see above), so this
    function alone no longer touches that table at all.
    """
    obs_stmt = select(
        func.count().label("total_observations"),
        func.count(func.distinct(AgriPriceObservation.district_id)).label("districts_covered"),
        func.count(func.distinct(AgriPriceObservation.market_id)).label("markets_with_data"),
        func.count(func.distinct(AgriPriceObservation.commodity_id)).label("commodities_tracked"),
        func.count().filter(AgriPriceObservation.is_anomalous).label("anomalous_observations"),
        func.min(AgriPriceObservation.arrival_date).label("earliest_observation_date"),
        func.max(AgriPriceObservation.arrival_date).label("latest_observation_date"),
    ).select_from(AgriPriceObservation)
    obs = db.execute(obs_stmt).one()

    # "Known markets" means the full discovered universe (catalog + sampled
    # bycatch), not just markets that have been attempted — a market only
    # gets a checkpoint row once a crawl actually reaches it, so counting
    # checkpoint rows alone under-counts the ones still untouched (e.g. 58
    # attempted vs. 80 truly known, per the Phase 6M report). The caller-
    # supplied `markets_discovered` (the most recent run's own count) is the
    # best persisted source for that full universe; fall back to the
    # checkpoint row count only if no run has ever completed yet.
    crawl_stmt = select(
        func.count().label("checkpoint_row_count"),
        func.count().filter(AgriMarketCrawlStatus.status == CrawlStatus.completed).label("markets_completed"),
    ).select_from(AgriMarketCrawlStatus)
    crawl = db.execute(crawl_stmt).one()

    known_markets_total = max(markets_discovered or 0, crawl.checkpoint_row_count)
    full_coverage_achieved = known_markets_total > 0 and crawl.markets_completed == known_markets_total

    return {
        "total_observations": obs.total_observations,
        "districts_covered": obs.districts_covered,
        "markets_with_data": obs.markets_with_data,
        "commodities_tracked": obs.commodities_tracked,
        "anomalous_observations": obs.anomalous_observations,
        "earliest_observation_date": obs.earliest_observation_date,
        "latest_observation_date": obs.latest_observation_date,
        "known_markets_total": known_markets_total,
        "markets_completed": crawl.markets_completed,
        "full_coverage_achieved": full_coverage_achieved,
    }


def latest_observation_date(db: Session) -> date | None:
    return db.execute(select(func.max(AgriPriceObservation.arrival_date))).scalar_one_or_none()


def last_ingestion_completed_at(db: Session):
    stmt = select(func.max(AgriIngestionRun.completed_at)).where(AgriIngestionRun.completed_at.is_not(None))
    return db.execute(stmt).scalar_one_or_none()


def latest_ingestion_run(db: Session) -> AgriIngestionRun | None:
    """The most recent ingestion run ever recorded, regardless of status —
    None means ingestion has never been triggered at all (as distinct from
    a run that was triggered and failed). Used to report an honest
    ingestion state on the dashboard rather than inferring it from
    checkpoint/market counts, which are silent-zero under both conditions."""
    stmt = select(AgriIngestionRun).order_by(AgriIngestionRun.id.desc()).limit(1)
    return db.execute(stmt).scalars().first()
