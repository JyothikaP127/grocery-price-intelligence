class NotFoundError(Exception):
    """Raised when a referenced entity (product, area, source...) doesn't exist."""


class ValidationError(Exception):
    """Raised for invalid input that isn't a 404 (bad price, bad currency, etc.)."""


class ConflictError(Exception):
    """Raised when a request conflicts with existing state (e.g. duplicate email)."""


class AuthenticationError(Exception):
    """Raised for invalid credentials, or an invalid/expired/revoked token."""


class AuthorizationError(Exception):
    """Raised when an authenticated user lacks permission for the action."""
