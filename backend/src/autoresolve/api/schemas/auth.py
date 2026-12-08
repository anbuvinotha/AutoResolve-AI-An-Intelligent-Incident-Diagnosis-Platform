"""Auth-related API schemas."""

from __future__ import annotations

from pydantic import BaseModel, EmailStr, Field


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1)


class RefreshRequest(BaseModel):
    refresh_token: str = Field(min_length=1)


class UserPublic(BaseModel):
    id: str
    email: EmailStr
    role: str
    full_name: str | None = None
    is_active: bool = True


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"  # noqa: S105
    expires_in: int
    user: UserPublic


class CreateUserRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=10)
    role: str = Field(default="viewer")
    full_name: str | None = None


class UserListResponse(BaseModel):
    items: list[UserPublic]
