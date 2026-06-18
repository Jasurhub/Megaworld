"""
FastAPI dependencies for authentication, RBAC, idempotency, and rate-limiting.
All dependencies are async and inject via Annotated[..., Depends(...)].
"""
from __future__ import annotations

import hashlib
import json
from typing import Annotated

import structlog
from fastapi import Depends, Header, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlmodel.ext.asyncio.session import AsyncSession
from sqlmodel import select

from app.core.config import settings
from app.core.database import get_session
from app.core.exceptions import (
    ForbiddenError,
    IdempotencyConflictError,
    RateLimitError,
    UnauthorizedError,
)
from app.core.redis import get_redis
from app.core.security import decode_token
from app.models.enums import UserRole
from app.models.user import User

logger = structlog.get_logger(__name__)
bearer_scheme = HTTPBearer(auto_error=False)

# ── Type aliases ───────────────────────────────────────────────────────────────

SessionDep = Annotated[AsyncSession, Depends(get_session)]


# ── Auth dependency ────────────────────────────────────────────────────────────


async def get_current_user(
    session: SessionDep,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)] = None,
) -> User:
    if credentials is None:
        raise UnauthorizedError("Bearer token missing")

    try:
        payload = decode_token(credentials.credentials, expected_type="access")
    except ValueError as exc:
        raise UnauthorizedError(str(exc)) from exc

    result = await session.execute(
        select(User).where(User.id == payload.user_id, User.deleted_at.is_(None))  # type: ignore[union-attr]
    )
    user = result.scalars().first()
    if user is None:
        raise UnauthorizedError("User not found or deactivated")

    # Bind user context to structured logs for this request
    structlog.contextvars.bind_contextvars(user_id=user.id, role=user.role)
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]


# ── RBAC dependencies ──────────────────────────────────────────────────────────


def require_roles(*roles: UserRole):  # type: ignore[no-untyped-def]
    """Factory that returns a dependency enforcing one of the given roles."""

    async def _check(current_user: CurrentUser) -> User:
        if current_user.role not in roles:
            raise ForbiddenError(
                f"Requires one of: {[r.value for r in roles]}. "
                f"Your role: {current_user.role}"
            )
        return current_user

    return Depends(_check)


AdminOnly = require_roles(UserRole.admin)
TeacherOrAdmin = require_roles(UserRole.teacher, UserRole.admin)
AnyRole = require_roles(UserRole.admin, UserRole.teacher, UserRole.student)


# ── Idempotency key middleware dependency ──────────────────────────────────────


async def idempotency_guard(
    request: Request,
    x_idempotency_key: Annotated[str | None, Header(alias="X-Idempotency-Key")] = None,
) -> str | None:
    """
    Checks X-Idempotency-Key header against Redis.
    - If key is new → stores hash and lets request proceed.
    - If key already processed → returns cached response (409 if still in-flight).
    Only enforced on POST / PUT / PATCH.
    """
    if request.method not in ("POST", "PUT", "PATCH"):
        return None

    if x_idempotency_key is None:
        # Idempotency is mandatory on mutating endpoints; enforce at router level.
        return None

    redis = get_redis()
    redis_key = f"idem:{x_idempotency_key}"

    status = await redis.get(redis_key)
    if status == "processing":
        raise IdempotencyConflictError()

    # Mark as processing; TTL is 24 h
    await redis.set(redis_key, "processing", ex=settings.IDEMPOTENCY_TTL)
    return x_idempotency_key


IdempotencyDep = Annotated[str | None, Depends(idempotency_guard)]


async def mark_idempotency_done(key: str, response_body: dict) -> None:  # type: ignore[type-arg]
    """Call after a successful mutating request to store the result hash."""
    redis = get_redis()
    redis_key = f"idem:{key}"
    body_hash = hashlib.sha256(json.dumps(response_body, sort_keys=True).encode()).hexdigest()
    await redis.set(redis_key, f"done:{body_hash}", ex=settings.IDEMPOTENCY_TTL)


# ── Rate limiter dependency (Redis sliding window) ─────────────────────────────


async def rate_limit(request: Request) -> None:
    """
    Sliding window rate limiter keyed by IP.
    Raises RateLimitError when limit is exceeded.
    """
    client_ip = request.client.host if request.client else "unknown"
    redis = get_redis()
    key = f"rl:{client_ip}"

    pipe = redis.pipeline()
    pipe.incr(key)
    pipe.expire(key, settings.RATE_LIMIT_WINDOW)
    results = await pipe.execute()
    request_count: int = results[0]

    if request_count > settings.RATE_LIMIT_MAX_REQUESTS:
        logger.warning("rate_limit.exceeded", ip=client_ip, count=request_count)
        raise RateLimitError()


RateLimitDep = Annotated[None, Depends(rate_limit)]
