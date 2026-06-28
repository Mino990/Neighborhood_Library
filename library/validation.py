"""Small, dependency-free validation helpers."""
import re

from .errors import APIError

_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def require(data, *fields):
    """Ensure the request body is a JSON object with the given fields set."""
    if not isinstance(data, dict):
        raise APIError("Request body must be a JSON object.")
    missing = [f for f in fields if data.get(f) in (None, "")]
    if missing:
        raise APIError(f"Missing required field(s): {', '.join(missing)}")


def valid_email(email):
    if not _EMAIL_RE.match(email or ""):
        raise APIError("Invalid email address.")


def positive_int(value, name, default=None):
    """Coerce/validate an optional positive integer."""
    if value is None:
        return default
    if not isinstance(value, int) or isinstance(value, bool) or value < 1:
        raise APIError(f"{name} must be a positive integer.")
    return value
