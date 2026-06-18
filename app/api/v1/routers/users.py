"""
Users router — CRUD for user accounts.
GET    /api/v1/users          (admin only, cursor paginated)
GET    /api/v1/users/me       (any authenticated user)
GET    /api/v1/users/{id}     (admin only)
PATCH  /api/v1/users/{id}     (admin or self)
DELETE /api/v1/users/{id}     (admin only — soft delete)
"""
from __future__ import annotations

from datetime import UTC, datetime
from typing import Annotated

import structlog
from fastapi import APIRouter, Depends, Query
from fastapi.responses import Response
from sqlmodel import select

from app.api.v1.deps import (
    AdminOnly,
    CurrentUser,
    IdempotencyDep,
    SessionDep,
    TeacherOrAdmin,
    require_roles,
)
from app.core.exceptions import ConflictError, ForbiddenError, NotFoundError
from app.models.enums import UserRole
from app.models.user import User
from app.schemas import CursorPage, UserCreate, UserRead, UserUpdate
from app.core.security import hash_password

router = APIRouter(prefix="/users", tags=["users"])
logger = structlog.get_logger(__name__)


def _check_active(user: User | None, user_id: int) -> User:
    if user is None or user.deleted_at is not None:
        raise NotFoundError("User", user_id)
    return user


# ── GET /users (cursor paginated) ─────────────────────────────────────────────


@router.get("", response_model=CursorPage[UserRead])
async def list_users(
    session: SessionDep,
    _admin: Annotated[User, AdminOnly],
    cursor: int | None = Query(default=None, ge=1),
    limit: int = Query(default=20, ge=1, le=100),
) -> CursorPage[UserRead]:
    stmt = (
        select(User)
        .where(User.deleted_at.is_(None))  # type: ignore[union-attr]
        .order_by(User.id)
        .limit(limit + 1)
    )
    if cursor:
        stmt = stmt.where(User.id > cursor)

    result = await session.execute(stmt)
    rows = result.scalars().all()
    has_more = len(rows) > limit
    data = rows[:limit]
    next_cursor = data[-1].id if has_more and data else None

    return CursorPage(
        data=[UserRead.model_validate(u) for u in data],
        next_cursor=next_cursor,
        has_more=has_more,
    )


# ── GET /users/me ─────────────────────────────────────────────────────────────


@router.get("/me", response_model=UserRead)
async def get_me(current_user: CurrentUser) -> UserRead:
    return UserRead.model_validate(current_user)


# ── GET /users/{id} ───────────────────────────────────────────────────────────


@router.get("/{user_id}", response_model=UserRead)
async def get_user(
    user_id: int,
    session: SessionDep,
    _admin: Annotated[User, AdminOnly],
) -> UserRead:
    user = _check_active((await session.get(User, user_id)), user_id)
    return UserRead.model_validate(user)


# ── POST /users (admin creates any role) ──────────────────────────────────────


@router.post("", response_model=UserRead, status_code=201)
async def create_user(
    body: UserCreate,
    session: SessionDep,
    _admin: Annotated[User, AdminOnly],
    _idem: IdempotencyDep,
) -> UserRead:
    result = await session.execute(
        select(User).where(User.email == body.email, User.deleted_at.is_(None))
    )
    existing = result.scalars().first()
    if existing:
        raise ConflictError(f"Email '{body.email}' already exists")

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
    logger.info("user.created", user_id=user.id, role=user.role)
    return UserRead.model_validate(user)


# ── PATCH /users/{id} ─────────────────────────────────────────────────────────


@router.patch("/{user_id}", response_model=UserRead)
async def update_user(
    user_id: int,
    body: UserUpdate,
    session: SessionDep,
    current_user: CurrentUser,
    _idem: IdempotencyDep,
) -> UserRead:
    user = _check_active(await session.get(User, user_id), user_id)

    # Only admin or the user themselves can update
    if current_user.role != UserRole.admin and current_user.id != user_id:
        raise ForbiddenError("You can only update your own profile")

    if body.name is not None:
        user.name = body.name
    if body.parent_phone is not None:
        user.parent_phone = body.parent_phone
    user.updated_at = datetime.now(UTC)

    session.add(user)
    await session.flush()
    await session.refresh(user)
    return UserRead.model_validate(user)


# ── DELETE /users/{id} (soft) ─────────────────────────────────────────────────


@router.delete("/{user_id}", response_class=Response)
async def delete_user(
    user_id: int,
    session: SessionDep,
    current_user: CurrentUser,
    _admin: Annotated[User, AdminOnly],
) -> Response:
    user = _check_active(await session.get(User, user_id), user_id)
    user.soft_delete()
    session.add(user)
    logger.info("user.soft_deleted", user_id=user_id, by=current_user.id)
    return Response(status_code=204)
