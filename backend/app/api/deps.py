from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.user import User
from app.services import auth_service
from app.services.exceptions import AuthenticationError

_bearer_scheme = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    """Reusable auth dependency: validates the Authorization: Bearer <token>
    header and loads the current user. Any route can depend on this instead
    of re-implementing token validation."""
    if credentials is None or not credentials.credentials:
        raise AuthenticationError("Missing access token")
    return auth_service.get_current_user(db, access_token=credentials.credentials)
