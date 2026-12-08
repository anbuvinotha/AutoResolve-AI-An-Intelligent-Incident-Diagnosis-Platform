"""Authentication and admin user routes."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Request

from autoresolve.api.deps import get_auth_service, get_current_user, require_role
from autoresolve.api.schemas.auth import (
    CreateUserRequest,
    LoginRequest,
    RefreshRequest,
    TokenResponse,
    UserListResponse,
    UserPublic,
)
from autoresolve.application.services.auth import AuthService

auth_router = APIRouter(prefix="/auth", tags=["auth"])
admin_router = APIRouter(prefix="/admin", tags=["admin"])


@auth_router.post("/login", response_model=TokenResponse)
async def login(
    body: LoginRequest,
    request: Request,
    service: AuthService = Depends(get_auth_service),
) -> TokenResponse:
    result = await service.login(
        email=str(body.email),
        password=body.password,
        ip_address=request.client.host if request.client else None,
    )
    return TokenResponse.model_validate(result)


@auth_router.post("/refresh", response_model=TokenResponse)
async def refresh(
    body: RefreshRequest,
    service: AuthService = Depends(get_auth_service),
) -> TokenResponse:
    result = await service.refresh(body.refresh_token)
    return TokenResponse.model_validate(result)


@auth_router.get("/me", response_model=UserPublic)
async def me(
    user: Annotated[dict[str, object], Depends(get_current_user)],
    service: AuthService = Depends(get_auth_service),
) -> UserPublic:
    return UserPublic.model_validate(await service.me(str(user["id"])))


@admin_router.get("/users", response_model=UserListResponse)
async def list_users(
    actor: Annotated[dict[str, object], Depends(require_role("admin"))],
    service: AuthService = Depends(get_auth_service),
) -> UserListResponse:
    items = await service.list_users(actor=actor)
    return UserListResponse(items=[UserPublic.model_validate(i) for i in items])


@admin_router.post("/users", response_model=UserPublic, status_code=201)
async def create_user(
    body: CreateUserRequest,
    actor: Annotated[dict[str, object], Depends(require_role("admin"))],
    service: AuthService = Depends(get_auth_service),
) -> UserPublic:
    created = await service.create_user(
        actor=actor,
        email=str(body.email),
        password=body.password,
        role=body.role,
        full_name=body.full_name,
    )
    return UserPublic.model_validate(created)
