"""A single exception type for predictable, JSON-friendly errors."""


class APIError(Exception):
    """Raise this anywhere to return a clean JSON error to the client.

        raise APIError("Book not found", 404)
    """

    def __init__(self, message, status=400):
        super().__init__(message)
        self.message = message
        self.status = status
