"""Shared compiler errors."""


class PackError(ValueError):
    """Raised when a language pack is missing required fields or is malformed."""
