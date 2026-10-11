from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.price_source import PriceSource


def list_price_sources(db: Session, *, active_only: bool = True) -> list[PriceSource]:
    stmt = select(PriceSource).order_by(PriceSource.name)
    if active_only:
        stmt = stmt.where(PriceSource.is_active.is_(True))
    return list(db.execute(stmt).scalars().all())


def get_price_source(db: Session, source_id: int) -> PriceSource | None:
    return db.get(PriceSource, source_id)
