"""
Auth router — login, refresh, logout.
POST /api/v1/auth/login     → access + refresh tokens
POST /api/v1/auth/refresh   → new access token
POST /api/v1/auth/logout    → blacklist refresh token in Redis
POST /api/v1/auth/register  → create student account (open endpoint)
"""
from __future__ import annotations

from typing import Annotated

import structlog
from fastapi import APIRouter, Header
from fastapi.responses import Response
from sqlmodel import select

from app.api.v1.deps import IdempotencyDep, SessionDep
from app.core.config import settings
from app.core.exceptions import ConflictError, NotFoundError, UnauthorizedError
from app.core.redis import get_redis
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)
from app.models.enums import UserRole
from app.models.user import User
from app.schemas import (
    AccessTokenResponse,
    LoginRequest,
    RefreshRequest,
    TokenResponse,
    UserCreate,
    UserRead,
)

router = APIRouter(prefix="/auth", tags=["auth"])
logger = structlog.get_logger(__name__)

_REFRESH_BLACKLIST_PREFIX = "rt:blacklist:"


# ── Register ───────────────────────────────────────────────────────────────────


@router.post("/register", response_model=UserRead, status_code=201)
async def register(
    body: UserCreate,
    session: SessionDep,
    _idem: IdempotencyDep,
) -> UserRead:
    """Open registration — creates a student account."""
    result = await session.execute(
        select(User).where(User.email == body.email, User.deleted_at.is_(None))
    )
    existing = result.scalars().first()
    if existing:
        raise ConflictError(f"Email '{body.email}' is already registered")

    user = User(
        name=body.name,
        email=body.email,
        password_hash=hash_password(body.password),
        role=UserRole(body.role),
        parent_phone=body.parent_phone,
    )
    session.add(user)
    await session.flush()
    await session.refresh(user)
    logger.info("auth.registered", user_id=user.id, role=user.role)
    return UserRead.model_validate(user)


# ── Login ──────────────────────────────────────────────────────────────────────


@router.post("/login", response_model=TokenResponse)
async def login(body: LoginRequest, session: SessionDep) -> TokenResponse:
    result = await session.execute(
        select(User).where(User.email == body.email, User.deleted_at.is_(None))
    )
    user = result.scalars().first()

    if user is None or not verify_password(body.password, user.password_hash):
        raise UnauthorizedError("Invalid email or password")

    access_token = create_access_token(user.id, user.role)  # type: ignore[arg-type]
    refresh_token = create_refresh_token(user.id)  # type: ignore[arg-type]

    logger.info("auth.login", user_id=user.id)
    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
    )


# ── Refresh ────────────────────────────────────────────────────────────────────


@router.post("/refresh", response_model=AccessTokenResponse)
async def refresh(body: RefreshRequest, session: SessionDep) -> AccessTokenResponse:
    try:
        payload = decode_token(body.refresh_token, expected_type="refresh")
    except ValueError as exc:
        raise UnauthorizedError(str(exc)) from exc

    # Check blacklist
    redis = get_redis()
    bl_key = f"{_REFRESH_BLACKLIST_PREFIX}{body.refresh_token}"
    if await redis.get(bl_key):
        raise UnauthorizedError("Refresh token has been revoked")

    result = await session.execute(
        select(User).where(User.id == payload.user_id, User.deleted_at.is_(None))
    )
    user = result.scalars().first()
    if user is None:
        raise UnauthorizedError("User not found")

    # Rotate: blacklist old token, issue new access token
    ttl = int((payload.exp.timestamp() - __import__("time").time()))
    if ttl > 0:
        await redis.set(bl_key, "1", ex=ttl)

    new_access = create_access_token(user.id, user.role)  # type: ignore[arg-type]
    logger.info("auth.refresh", user_id=user.id)
    return AccessTokenResponse(
        access_token=new_access,
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
    )


# ── Logout ─────────────────────────────────────────────────────────────────────


@router.post("/logout", response_class=Response)
async def logout(body: RefreshRequest) -> Response:
    """Blacklist the refresh token in Redis so it can never be rotated again."""
    try:
        payload = decode_token(body.refresh_token, expected_type="refresh")
    except ValueError:
        # Already invalid — treat as successful logout
        return Response(status_code=204)

    redis = get_redis()
    bl_key = f"{_REFRESH_BLACKLIST_PREFIX}{body.refresh_token}"
    ttl = int((payload.exp.timestamp() - __import__("time").time()))
    if ttl > 0:
        await redis.set(bl_key, "1", ex=ttl)
    logger.info("auth.logout", user_id=payload.user_id)
    return Response(status_code=204)
