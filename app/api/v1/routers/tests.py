"""
Tests router.
GET    /api/v1/tests            (teacher/admin)
POST   /api/v1/tests            (teacher/admin)
GET    /api/v1/tests/{id}       (teacher/admin/student)
POST   /api/v1/tests/{id}/publish (teacher/admin)
GET    /api/v1/tests/{id}/start   (student - runs 3-tier algo)
POST   /api/v1/tests/{id}/submit  (student - saves answers)
"""
from __future__ import annotations

from datetime import UTC, datetime
from typing import Annotated

import structlog
from fastapi import APIRouter, Query
from sqlmodel import select

from app.api.v1.deps import CurrentUser, IdempotencyDep, SessionDep, TeacherOrAdmin
from app.core.exceptions import ConflictError, ForbiddenError, NotFoundError, ValidationError
from app.models.group import Group
from app.models.question import Option, Question
from app.models.result import StudentQuestionAnswer, TestResult
from app.models.test import GroupTest, GroupTestTopic
from app.models.user import User
from app.schemas import CursorPage, GroupTestCreate, GroupTestRead, TestSubmission
from app.services.grading import buffer_difficulty_update
from app.services.question_selector import generate_test_questions

router = APIRouter(prefix="/tests", tags=["tests"])
logger = structlog.get_logger(__name__)


@router.get("", response_model=CursorPage[GroupTestRead])
async def list_tests(
    session: SessionDep,
    _auth: Annotated[User, TeacherOrAdmin],
    group_id: int | None = Query(default=None),
    cursor: int | None = Query(default=None, ge=1),
    limit: int = Query(default=20, ge=1, le=100),
) -> CursorPage[GroupTestRead]:
    stmt = (
        select(GroupTest)
        .where(GroupTest.deleted_at.is_(None))  # type: ignore[union-attr]
        .order_by(GroupTest.id)
        .limit(limit + 1)
    )
    if group_id:
        stmt = stmt.where(GroupTest.group_id == group_id)
    if cursor:
        stmt = stmt.where(GroupTest.id > cursor)
    result = await session.execute(stmt)
    rows = result.scalars().all()
    has_more = len(rows) > limit
    data = rows[:limit]
    return CursorPage(
        data=[GroupTestRead.model_validate(t) for t in data],
        next_cursor=data[-1].id if has_more and data else None,
        has_more=has_more,
    )


@router.post("", response_model=GroupTestRead, status_code=201)
async def create_test(
    body: GroupTestCreate,
    session: SessionDep,
    current_user: CurrentUser,
    _auth: Annotated[User, TeacherOrAdmin],
    _idem: IdempotencyDep,
) -> GroupTestRead:
    group = await session.get(Group, body.group_id)
    if group is None or group.deleted_at is not None:
        raise NotFoundError("Group", body.group_id)

    test = GroupTest(
        group_id=body.group_id,
        teacher_id=current_user.id,
        total_questions=body.total_questions,
        start_time=body.start_time,
        end_time=body.end_time,
        duration_minutes=body.duration_minutes,
        is_multiple_attempts=body.is_multiple_attempts,
    )
    session.add(test)
    await session.flush()

    for topic_id in body.topic_ids:
        link = GroupTestTopic(group_test_id=test.id, topic_id=topic_id)  # type: ignore
        session.add(link)

    await session.flush()
    await session.refresh(test)
    return GroupTestRead.model_validate(test)


@router.post("/{test_id}/publish", response_model=GroupTestRead)
async def publish_test(
    test_id: int,
    session: SessionDep,
    _auth: Annotated[User, TeacherOrAdmin],
    _idem: IdempotencyDep,
) -> GroupTestRead:
    test = await session.get(GroupTest, test_id)
    if test is None or test.deleted_at is not None:
        raise NotFoundError("GroupTest", test_id)

    if test.is_published:
        raise ConflictError("Test is already published")

    test.is_published = True
    test.updated_at = datetime.now(UTC)
    session.add(test)
    await session.flush()
    return GroupTestRead.model_validate(test)


@router.post("/{test_id}/submit", status_code=201)
async def submit_test(
    test_id: int,
    body: TestSubmission,
    session: SessionDep,
    current_user: CurrentUser,
    _idem: IdempotencyDep,
) -> dict:  # type: ignore[type-arg]
    test = await session.get(GroupTest, test_id)
    if test is None or test.deleted_at is not None:
        raise NotFoundError("GroupTest", test_id)

    if not test.is_published:
        raise ForbiddenError("Test is not published")

    # Check if user already submitted and multiple attempts not allowed
    if not test.is_multiple_attempts:
        result = await session.execute(
            select(TestResult).where(
                TestResult.student_id == current_user.id,
                TestResult.group_test_id == test_id,
            )
        )
        existing = result.scalars().first()
        if existing and existing.submitted_at is not None:
            raise ConflictError("You have already submitted this test")

    correct_count = 0
    total_answered = len(body.answers)

    for ans in body.answers:
        option = await session.get(Option, ans.selected_option_id)
        if option is None or option.question_id != ans.question_id:
            raise ValidationError("Invalid option selected")

        is_correct = option.is_correct
        if is_correct:
            correct_count += 1

        sqa = StudentQuestionAnswer(
            student_id=current_user.id,  # type: ignore
            group_test_id=test_id,
            question_id=ans.question_id,
            selected_option_id=ans.selected_option_id,
            is_correct=is_correct,
        )
        session.add(sqa)

        await buffer_difficulty_update(ans.question_id, is_correct)

    score = (correct_count / test.total_questions) * 100 if test.total_questions > 0 else 0

    result_obj = TestResult(
        student_id=current_user.id,  # type: ignore
        group_test_id=test_id,
        score=score,
        submitted_at=datetime.now(UTC),
    )
    session.add(result_obj)
    await session.flush()

    return {
        "status": "submitted",
        "score": score,
        "correct_answers": correct_count,
        "total_answered": total_answered,
    }
