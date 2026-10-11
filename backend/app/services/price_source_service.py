from sqlalchemy.orm import Session

from app.models.price_source import PriceSource
from app.repositories import price_source_repo
from app.services.exceptions import NotFoundError


def list_price_sources(db: Session) -> list[PriceSource]:
    return price_source_repo.list_price_sources(db)


def get_price_source_or_404(db: Session, source_id: int) -> PriceSource:
    source = price_source_repo.get_price_source(db, source_id)
    if source is None:
        raise NotFoundError(f"Price source {source_id} not found")
    return source
