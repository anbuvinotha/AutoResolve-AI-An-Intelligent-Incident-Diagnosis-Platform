"""Domain-specific exceptions re-exported from core where shared."""

from autoresolve.core.errors import (
    AutoResolveError,
    DependencyUnavailableError,
    ForbiddenError,
    NotFoundError,
    UnauthorizedError,
    ValidationError,
)

__all__ = [
    "AutoResolveError",
    "DependencyUnavailableError",
    "ForbiddenError",
    "NotFoundError",
    "UnauthorizedError",
    "ValidationError",
]
