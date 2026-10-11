from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.area import Area


def list_areas(db: Session, *, active_only: bool = True) -> list[Area]:
    stmt = select(Area).order_by(Area.name)
    if active_only:
        stmt = stmt.where(Area.is_active.is_(True))
    return list(db.execute(stmt).scalars().all())


def get_area(db: Session, area_id: int) -> Area | None:
    return db.get(Area, area_id)
