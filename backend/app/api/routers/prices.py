from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.price import PriceComparisonOut, PriceOut
from app.services import price_service

router = APIRouter(prefix="/prices", tags=["prices"])


@router.get("", response_model=list[PriceOut])
def list_prices(
    product_id: int | None = None,
    area_id: int | None = None,
    source_id: int | None = None,
    offset: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    db: Session = Depends(get_db),
):
    return price_service.list_prices(
        db, product_id=product_id, area_id=area_id, source_id=source_id, offset=offset, limit=limit
    )


@router.get("/compare", response_model=PriceComparisonOut)
def compare_prices(
    product_id: int = Query(...),
    area_id: int = Query(...),
    db: Session = Depends(get_db),
):
    return price_service.compare_prices(db, product_id=product_id, area_id=area_id)
