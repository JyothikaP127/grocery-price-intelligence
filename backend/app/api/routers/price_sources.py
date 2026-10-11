from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.price_source import PriceSourceOut
from app.services import price_source_service

router = APIRouter(prefix="/price-sources", tags=["price-sources"])


@router.get("", response_model=list[PriceSourceOut])
def list_price_sources(db: Session = Depends(get_db)):
    return price_source_service.list_price_sources(db)
