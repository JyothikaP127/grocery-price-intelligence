class NotFoundError(Exception):
    """Raised when a referenced entity (product, area, source...) doesn't exist."""


class ValidationError(Exception):
    """Raised for invalid input that isn't a 404 (bad price, bad currency, etc.)."""
