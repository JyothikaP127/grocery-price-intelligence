from datetime import date

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.agri_catalog import CommodityListOut, DistrictListOut, MarketListOut
from app.schemas.agri_dashboard import DashboardSummaryOut, FreshnessOut
from app.schemas.agri_prices import CommodityCompareOut, HistoryOut, LatestPricesOut, MarketCompareOut
from app.services import agri_catalog_service, agri_dashboard_service, agri_price_service

router = APIRouter(prefix="/agri", tags=["agri"])


@router.get("/districts", response_model=DistrictListOut)
def list_districts(db: Session = Depends(get_db)):
    return {"districts": agri_catalog_service.list_districts(db)}


@router.get("/markets", response_model=MarketListOut)
def list_markets(district_id: int | None = None, db: Session = Depends(get_db)):
    return {"markets": agri_catalog_service.list_markets(db, district_id=district_id)}


@router.get("/commodities", response_model=CommodityListOut)
def list_commodities(search: str | None = None, db: Session = Depends(get_db)):
    return {"commodities": agri_catalog_service.list_commodities(db, search=search)}


@router.get("/prices/latest", response_model=LatestPricesOut)
def latest_prices(
    district_id: int | None = None,
    market_id: int | None = None,
    commodity_id: int | None = None,
    offset: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
):
    return agri_price_service.list_latest_prices(
        db, district_id=district_id, market_id=market_id, commodity_id=commodity_id, limit=limit, offset=offset
    )


@router.get("/prices/history", response_model=HistoryOut)
def price_history(
    commodity_id: int = Query(...),
    market_id: int | None = None,
    from_date: date | None = None,
    to_date: date | None = None,
    db: Session = Depends(get_db),
):
    return agri_price_service.get_history(
        db, commodity_id=commodity_id, market_id=market_id, from_date=from_date, to_date=to_date
    )


@router.get("/compare/markets", response_model=MarketCompareOut)
def compare_markets(
    commodity_id: int = Query(...),
    arrival_date: date | None = None,
    db: Session = Depends(get_db),
):
    return agri_price_service.compare_markets(db, commodity_id=commodity_id, arrival_date=arrival_date)


@router.get("/compare/commodities", response_model=CommodityCompareOut)
def compare_commodities(
    market_id: int = Query(...),
    arrival_date: date | None = None,
    db: Session = Depends(get_db),
):
    return agri_price_service.compare_commodities(db, market_id=market_id, arrival_date=arrival_date)


@router.get("/dashboard/summary", response_model=DashboardSummaryOut)
def dashboard_summary(db: Session = Depends(get_db)):
    return agri_dashboard_service.get_summary(db)


@router.get("/meta/freshness", response_model=FreshnessOut)
def freshness(db: Session = Depends(get_db)):
    return agri_dashboard_service.get_freshness(db)
