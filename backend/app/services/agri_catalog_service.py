from sqlalchemy.orm import Session

from app.repositories import agri_query_repo
from app.services.exceptions import NotFoundError


def list_districts(db: Session) -> list[dict]:
    rows = agri_query_repo.list_districts(db)
    return [{"id": d.id, "name": d.name, "market_count": count} for d, count in rows]


def list_markets(db: Session, *, district_id: int | None = None) -> list[dict]:
    if district_id is not None and agri_query_repo.get_district_by_id(db, district_id) is None:
        raise NotFoundError(f"District {district_id} not found")
    rows = agri_query_repo.list_markets(db, district_id=district_id)
    return [{"id": m.id, "name": m.name, "district": m.district, "crawl_status": status} for m, status in rows]


def list_commodities(db: Session, *, search: str | None = None) -> list[dict]:
    rows = agri_query_repo.list_commodities(db, search=search)
    return [{"id": c.id, "name": c.name, "market_count": count} for c, count in rows]
