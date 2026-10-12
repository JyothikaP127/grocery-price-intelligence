from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_current_admin_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.agri_ingestion import IngestionRunOut
from app.services import agri_ingestion_service

router = APIRouter(prefix="/agri/admin", tags=["agri-admin"])


@router.post("/ingest", response_model=IngestionRunOut)
def trigger_ingestion(
    current_user: User = Depends(get_current_admin_user), db: Session = Depends(get_db)
):
    """Manually trigger one Karnataka mandi-data ingestion run. Admin-only —
    not safe to expose publicly, since repeated triggering could exhaust
    the upstream API's rate limit. No scheduled/automatic ingestion exists
    yet (Phase 6B is backend-foundation only)."""
    return agri_ingestion_service.run_ingestion(db)
