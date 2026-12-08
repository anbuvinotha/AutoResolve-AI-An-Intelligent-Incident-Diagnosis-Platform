"""Shared exception hierarchy for the API and domain boundaries."""

from __future__ import annotations


class AutoResolveError(Exception):
    """Base application error."""

    def __init__(self, message: str, *, code: str = "autoresolve_error") -> None:
        super().__init__(message)
        self.message = message
        self.code = code


class NotFoundError(AutoResolveError):
    """Requested entity was not found."""

    def __init__(self, message: str = "Resource not found") -> None:
        super().__init__(message, code="not_found")


class ValidationError(AutoResolveError):
    """Domain or application validation failure."""

    def __init__(self, message: str = "Validation failed") -> None:
        super().__init__(message, code="validation_error")


class UnauthorizedError(AutoResolveError):
    """Authentication failure."""

    def __init__(self, message: str = "Unauthorized") -> None:
        super().__init__(message, code="unauthorized")


class ForbiddenError(AutoResolveError):
    """Authorization failure."""

    def __init__(self, message: str = "Forbidden") -> None:
        super().__init__(message, code="forbidden")


class DependencyUnavailableError(AutoResolveError):
    """External dependency is unavailable (Warehouse, Vector Search, LLM)."""

    def __init__(self, message: str, *, code: str = "dependency_unavailable") -> None:
        super().__init__(message, code=code)
