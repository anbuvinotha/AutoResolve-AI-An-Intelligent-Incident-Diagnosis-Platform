"""FastAPI dependency injection helpers."""

from __future__ import annotations

from collections.abc import Callable
from typing import Annotated, Any

from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from autoresolve.api.container import AppContainer
from autoresolve.application.services.auth import AuthService
from autoresolve.application.services.incidents import DiagnosisOrchestrator, IncidentService
from autoresolve.core.errors import ForbiddenError, UnauthorizedError
from autoresolve.domain.auth import role_at_least
from autoresolve.infrastructure.auth import decode_token, require_token_type

_bearer = HTTPBearer(auto_error=False)


def get_container(request: Request) -> AppContainer:
    container = getattr(request.app.state, "container", None)
    if container is None:
        raise RuntimeError("application container is not initialized")
    return container  # type: ignore[no-any-return]


def get_incident_service(request: Request) -> IncidentService:
    return get_container(request).incident_service


def get_diagnosis_orchestrator(request: Request) -> DiagnosisOrchestrator:
    return get_container(request).diagnosis_orchestrator


def get_auth_service(request: Request) -> AuthService:
    return get_container(request).auth_service


async def get_current_user(
    request: Request,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
) -> dict[str, object]:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise UnauthorizedError("missing bearer token")
    container = get_container(request)
    settings = container.settings
    payload = decode_token(
        credentials.credentials,
        secret=settings.jwt_secret_key,
        algorithm=settings.jwt_algorithm,
    )
    require_token_type(payload, "access")
    user_id = str(payload.get("sub") or "")
    user = await container.user_repo.get_by_id(user_id)
    if user is None or not bool(user.get("is_active", True)):
        raise UnauthorizedError("user not found or inactive")
    return {
        "id": user["id"],
        "email": user["email"],
        "role": user["role"],
        "full_name": user.get("full_name"),
        "is_active": user.get("is_active", True),
    }


def require_role(minimum: str) -> Callable[..., Any]:
    async def _dependency(
        user: Annotated[dict[str, object], Depends(get_current_user)],
    ) -> dict[str, object]:
        if not role_at_least(str(user["role"]), minimum):
            raise ForbiddenError(f"requires role {minimum} or higher")
        return user

    return _dependency
