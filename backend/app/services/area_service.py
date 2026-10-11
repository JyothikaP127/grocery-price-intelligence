from sqlalchemy.orm import Session

from app.models.area import Area
from app.repositories import area_repo
from app.services.exceptions import NotFoundError


def list_areas(db: Session) -> list[Area]:
    return area_repo.list_areas(db)


def get_area_or_404(db: Session, area_id: int) -> Area:
    area = area_repo.get_area(db, area_id)
    if area is None:
        raise NotFoundError(f"Area {area_id} not found")
    return area
