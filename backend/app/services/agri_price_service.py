from datetime import date

from sqlalchemy.orm import Session

from app.repositories import agri_query_repo
from app.services.exceptions import NotFoundError, ValidationError


def _validate_filters(db: Session, *, district_id=None, market_id=None, commodity_id=None) -> None:
    if district_id is not None and agri_query_repo.get_district_by_id(db, district_id) is None:
        raise NotFoundError(f"District {district_id} not found")
    if market_id is not None and agri_query_repo.get_market_by_id(db, market_id) is None:
        raise NotFoundError(f"Market {market_id} not found")
    if commodity_id is not None and agri_query_repo.get_commodity_by_id(db, commodity_id) is None:
        raise NotFoundError(f"Commodity {commodity_id} not found")


def list_latest_prices(
    db: Session,
    *,
    district_id: int | None = None,
    market_id: int | None = None,
    commodity_id: int | None = None,
    limit: int = 50,
    offset: int = 0,
) -> dict:
    _validate_filters(db, district_id=district_id, market_id=market_id, commodity_id=commodity_id)
    observations, total = agri_query_repo.list_latest_prices(
        db, district_id=district_id, market_id=market_id, commodity_id=commodity_id, limit=limit, offset=offset
    )
    return {"observations": observations, "total": total, "limit": limit, "offset": offset}


def get_history(
    db: Session,
    *,
    commodity_id: int,
    market_id: int | None = None,
    from_date: date | None = None,
    to_date: date | None = None,
) -> dict:
    if from_date is not None and to_date is not None and from_date > to_date:
        raise ValidationError("from_date must not be after to_date")

    commodity = agri_query_repo.get_commodity_by_id(db, commodity_id)
    if commodity is None:
        raise NotFoundError(f"Commodity {commodity_id} not found")

    if market_id is not None:
        market = agri_query_repo.get_market_by_id(db, market_id)
        if market is None:
            raise NotFoundError(f"Market {market_id} not found")
        rows = agri_query_repo.market_specific_history(
            db, market_id=market_id, commodity_id=commodity_id, from_date=from_date, to_date=to_date
        )
        series = [
            {
                "arrival_date": r.arrival_date,
                "min_price": r.min_price,
                "max_price": r.max_price,
                "modal_price": r.modal_price,
                "is_anomalous": r.is_anomalous,
                "data_points": None,
            }
            for r in rows
        ]
        return {"mode": "market_specific", "commodity": commodity, "market": market, "series": series}

    rows = agri_query_repo.state_average_history(
        db, commodity_id=commodity_id, from_date=from_date, to_date=to_date
    )
    series = [
        {
            "arrival_date": arrival_date,
            "min_price": avg_min,
            "max_price": avg_max,
            "modal_price": avg_modal,
            "is_anomalous": None,
            "data_points": count,
        }
        for arrival_date, avg_min, avg_max, avg_modal, count in rows
    ]
    return {"mode": "state_average", "commodity": commodity, "market": None, "series": series}


def compare_markets(db: Session, *, commodity_id: int, arrival_date: date | None = None) -> dict:
    commodity = agri_query_repo.get_commodity_by_id(db, commodity_id)
    if commodity is None:
        raise NotFoundError(f"Commodity {commodity_id} not found")

    if arrival_date is None:
        arrival_date = agri_query_repo.latest_date_for_commodity(db, commodity_id)
        if arrival_date is None:
            return {"commodity": commodity, "arrival_date": None, "markets": []}

    rows = agri_query_repo.compare_markets_for_commodity(db, commodity_id=commodity_id, arrival_date=arrival_date)
    markets = [
        {
            "market": r.market,
            "variety": r.variety,
            "grade": r.grade,
            "modal_price": r.modal_price,
            "is_anomalous": r.is_anomalous,
        }
        for r in rows
    ]
    return {"commodity": commodity, "arrival_date": arrival_date, "markets": markets}


def compare_commodities(db: Session, *, market_id: int, arrival_date: date | None = None) -> dict:
    market = agri_query_repo.get_market_by_id(db, market_id)
    if market is None:
        raise NotFoundError(f"Market {market_id} not found")

    if arrival_date is None:
        arrival_date = agri_query_repo.latest_date_for_market(db, market_id)
        if arrival_date is None:
            return {"market": market, "arrival_date": None, "commodities": []}

    rows = agri_query_repo.compare_commodities_for_market(db, market_id=market_id, arrival_date=arrival_date)
    commodities = [
        {
            "commodity": r.commodity,
            "variety": r.variety,
            "grade": r.grade,
            "modal_price": r.modal_price,
            "is_anomalous": r.is_anomalous,
        }
        for r in rows
    ]
    return {"market": market, "arrival_date": arrival_date, "commodities": commodities}
