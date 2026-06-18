"""
Groups router.
GET    /api/v1/groups            (teacher/admin)
POST   /api/v1/groups            (teacher/admin)
GET    /api/v1/groups/{id}       (teacher/admin)
DELETE /api/v1/groups/{id}       (teacher/admin — soft)
POST   /api/v1/groups/{id}/students/{student_id}   (teacher/admin — add student)
DELETE /api/v1/groups/{id}/students/{student_id}   (teacher/admin — remove)
"""
from __future__ import annotations

from datetime import UTC, datetime
from typing import Annotated

import structlog
from fastapi import APIRouter, Query
from fastapi.responses import Response
from sqlmodel import select

from app.api.v1.deps import CurrentUser, IdempotencyDep, SessionDep, TeacherOrAdmin
from app.core.exceptions import ConflictError, NotFoundError
from app.models.group import Group, GroupStudent
from app.models.user import User
from app.schemas import CursorPage, GroupCreate, GroupRead

router = APIRouter(prefix="/groups", tags=["groups"])
logger = structlog.get_logger(__name__)


@router.get("", response_model=CursorPage[GroupRead])
async def list_groups(
    session: SessionDep,
    current_user: CurrentUser,
    _auth: Annotated[User, TeacherOrAdmin],
    cursor: int | None = Query(default=None, ge=1),
    limit: int = Query(default=20, ge=1, le=100),
) -> CursorPage[GroupRead]:
    stmt = (
        select(Group)
        .where(Group.deleted_at.is_(None))  # type: ignore[union-attr]
        .order_by(Group.id)
        .limit(limit + 1)
    )
    if cursor:
        stmt = stmt.where(Group.id > cursor)
    result = await session.execute(stmt)
    rows = result.scalars().all()
    has_more = len(rows) > limit
    data = rows[:limit]
    return CursorPage(
        data=[GroupRead.model_validate(g) for g in data],
        next_cursor=data[-1].id if has_more and data else None,
        has_more=has_more,
    )


@router.post("", response_model=GroupRead, status_code=201)
async def create_group(
    body: GroupCreate,
    session: SessionDep,
    current_user: CurrentUser,
    _auth: Annotated[User, TeacherOrAdmin],
    _idem: IdempotencyDep,
) -> GroupRead:
    group = Group(
        group_name=body.group_name,
        created_by_teacher_id=current_user.id,
    )
    session.add(group)
    await session.flush()
    await session.refresh(group)
    return GroupRead.model_validate(group)


@router.get("/{group_id}", response_model=GroupRead)
async def get_group(
    group_id: int,
    session: SessionDep,
    _auth: Annotated[User, TeacherOrAdmin],
) -> GroupRead:
    group = await session.get(Group, group_id)
    if group is None or group.deleted_at is not None:
        raise NotFoundError("Group", group_id)
    return GroupRead.model_validate(group)


@router.delete("/{group_id}", response_class=Response)
async def delete_group(
    group_id: int,
    session: SessionDep,
    current_user: CurrentUser,
    _auth: Annotated[User, TeacherOrAdmin],
) -> Response:
    group = await session.get(Group, group_id)
    if group is None or group.deleted_at is not None:
        raise NotFoundError("Group", group_id)
    group.soft_delete()
    session.add(group)
    logger.info("group.soft_deleted", group_id=group_id, by=current_user.id)
    return Response(status_code=204)


@router.post("/{group_id}/students/{student_id}", status_code=201)
async def add_student(
    group_id: int,
    student_id: int,
    session: SessionDep,
    _auth: Annotated[User, TeacherOrAdmin],
) -> dict:  # type: ignore[type-arg]
    group = await session.get(Group, group_id)
    if group is None or group.deleted_at is not None:
        raise NotFoundError("Group", group_id)

    student = await session.get(User, student_id)
    if student is None or student.deleted_at is not None:
        raise NotFoundError("User", student_id)

    result = await session.execute(
        select(GroupStudent).where(
            GroupStudent.group_id == group_id,
            GroupStudent.student_id == student_id,
        )
    )
    existing = result.scalars().first()
    if existing:
        raise ConflictError("Student already in this group")

    link = GroupStudent(group_id=group_id, student_id=student_id)
    session.add(link)
    return {"status": "added", "group_id": group_id, "student_id": student_id}


@router.delete("/{group_id}/students/{student_id}", response_class=Response)
async def remove_student(
    group_id: int,
    student_id: int,
    session: SessionDep,
    _auth: Annotated[User, TeacherOrAdmin],
) -> Response:
    result = await session.execute(
        select(GroupStudent).where(
            GroupStudent.group_id == group_id,
            GroupStudent.student_id == student_id,
        )
    )
    link = result.scalars().first()
    if link is None:
        raise NotFoundError("GroupStudent", f"{group_id}/{student_id}")
    await session.delete(link)
    return Response(status_code=204)
