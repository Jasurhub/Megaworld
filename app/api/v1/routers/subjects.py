"""
Subjects / Sections / Topics router — 3-tier content hierarchy.
All content operations require Teacher or Admin.

Subjects:  GET /subjects  POST /subjects  PATCH /subjects/{id}  DELETE /subjects/{id}
Sections:  GET /sections  POST /sections  PATCH /sections/{id}  DELETE /sections/{id}
Topics:    GET /topics    POST /topics    PATCH /topics/{id}    DELETE /topics/{id}
Questions: GET /questions POST /questions PATCH /questions/{id} DELETE /questions/{id}
"""
from __future__ import annotations

from datetime import UTC, datetime
from typing import Annotated

import structlog
from fastapi import APIRouter, Query
from fastapi.responses import Response
from sqlmodel import select

from app.api.v1.deps import CurrentUser, IdempotencyDep, SessionDep, TeacherOrAdmin
from app.core.exceptions import NotFoundError
from app.models.content import Section, Topic
from app.models.question import Option, Question
from app.models.subject import Subject, TeacherSubject
from app.models.user import User
from app.schemas import (
    CursorPage,
    OptionCreate,
    QuestionCreate,
    QuestionRead,
    SectionCreate,
    SectionRead,
    SubjectCreate,
    SubjectRead,
    TopicCreate,
    TopicRead,
)

router = APIRouter(tags=["subjects"])
logger = structlog.get_logger(__name__)


# ── SUBJECTS ───────────────────────────────────────────────────────────────────


@router.get("/subjects", response_model=CursorPage[SubjectRead])
async def list_subjects(
    session: SessionDep,
    _auth: Annotated[User, TeacherOrAdmin],
    cursor: int | None = Query(default=None, ge=1),
    limit: int = Query(default=20, ge=1, le=100),
) -> CursorPage[SubjectRead]:
    stmt = (
        select(Subject)
        .where(Subject.deleted_at.is_(None))  # type: ignore[union-attr]
        .order_by(Subject.id)
        .limit(limit + 1)
    )
    if cursor:
        stmt = stmt.where(Subject.id > cursor)
    result = await session.execute(stmt)
    rows = result.scalars().all()
    has_more = len(rows) > limit
    data = rows[:limit]
    return CursorPage(
        data=[SubjectRead.model_validate(s) for s in data],
        next_cursor=data[-1].id if has_more and data else None,
        has_more=has_more,
    )


@router.post("/subjects", response_model=SubjectRead, status_code=201)
async def create_subject(
    body: SubjectCreate,
    session: SessionDep,
    current_user: CurrentUser,
    _auth: Annotated[User, TeacherOrAdmin],
    _idem: IdempotencyDep,
) -> SubjectRead:
    subject = Subject(subject_name=body.subject_name, created_by=current_user.id)
    session.add(subject)
    await session.flush()
    await session.refresh(subject)
    return SubjectRead.model_validate(subject)


@router.patch("/subjects/{subject_id}", response_model=SubjectRead)
async def update_subject(
    subject_id: int,
    body: SubjectCreate,
    session: SessionDep,
    _auth: Annotated[User, TeacherOrAdmin],
    _idem: IdempotencyDep,
) -> SubjectRead:
    subject = await session.get(Subject, subject_id)
    if subject is None or subject.deleted_at is not None:
        raise NotFoundError("Subject", subject_id)
    subject.subject_name = body.subject_name
    subject.updated_at = datetime.now(UTC)
    session.add(subject)
    await session.flush()
    return SubjectRead.model_validate(subject)


@router.delete("/subjects/{subject_id}", response_class=Response)
async def delete_subject(
    subject_id: int,
    session: SessionDep,
    _auth: Annotated[User, TeacherOrAdmin],
) -> Response:
    subject = await session.get(Subject, subject_id)
    if subject is None or subject.deleted_at is not None:
        raise NotFoundError("Subject", subject_id)
    subject.soft_delete()
    session.add(subject)
    return Response(status_code=204)


# ── SECTIONS ───────────────────────────────────────────────────────────────────


@router.get("/sections", response_model=CursorPage[SectionRead])
async def list_sections(
    session: SessionDep,
    _auth: Annotated[User, TeacherOrAdmin],
    subject_id: int | None = Query(default=None),
    cursor: int | None = Query(default=None, ge=1),
    limit: int = Query(default=20, ge=1, le=100),
) -> CursorPage[SectionRead]:
    stmt = (
        select(Section)
        .where(Section.deleted_at.is_(None))  # type: ignore[union-attr]
        .order_by(Section.id)
        .limit(limit + 1)
    )
    if subject_id:
        stmt = stmt.where(Section.subject_id == subject_id)
    if cursor:
        stmt = stmt.where(Section.id > cursor)
    result = await session.execute(stmt)
    rows = result.scalars().all()
    has_more = len(rows) > limit
    data = rows[:limit]
    return CursorPage(
        data=[SectionRead.model_validate(s) for s in data],
        next_cursor=data[-1].id if has_more and data else None,
        has_more=has_more,
    )


@router.post("/sections", response_model=SectionRead, status_code=201)
async def create_section(
    body: SectionCreate,
    session: SessionDep,
    _auth: Annotated[User, TeacherOrAdmin],
    _idem: IdempotencyDep,
) -> SectionRead:
    subject = await session.get(Subject, body.subject_id)
    if subject is None or subject.deleted_at is not None:
        raise NotFoundError("Subject", body.subject_id)
    section = Section(section_name=body.section_name, subject_id=body.subject_id)
    session.add(section)
    await session.flush()
    await session.refresh(section)
    return SectionRead.model_validate(section)


@router.patch("/sections/{section_id}", response_model=SectionRead)
async def update_section(
    section_id: int,
    body: SectionCreate,
    session: SessionDep,
    _auth: Annotated[User, TeacherOrAdmin],
    _idem: IdempotencyDep,
) -> SectionRead:
    section = await session.get(Section, section_id)
    if section is None or section.deleted_at is not None:
        raise NotFoundError("Section", section_id)
    section.section_name = body.section_name
    section.updated_at = datetime.now(UTC)
    session.add(section)
    await session.flush()
    return SectionRead.model_validate(section)


@router.delete("/sections/{section_id}", response_class=Response)
async def delete_section(
    section_id: int,
    session: SessionDep,
    _auth: Annotated[User, TeacherOrAdmin],
) -> Response:
    section = await session.get(Section, section_id)
    if section is None or section.deleted_at is not None:
        raise NotFoundError("Section", section_id)
    section.soft_delete()
    session.add(section)
    return Response(status_code=204)


# ── TOPICS ─────────────────────────────────────────────────────────────────────


@router.get("/topics", response_model=CursorPage[TopicRead])
async def list_topics(
    session: SessionDep,
    _auth: Annotated[User, TeacherOrAdmin],
    section_id: int | None = Query(default=None),
    cursor: int | None = Query(default=None, ge=1),
    limit: int = Query(default=20, ge=1, le=100),
) -> CursorPage[TopicRead]:
    stmt = (
        select(Topic)
        .where(Topic.deleted_at.is_(None))  # type: ignore[union-attr]
        .order_by(Topic.id)
        .limit(limit + 1)
    )
    if section_id:
        stmt = stmt.where(Topic.section_id == section_id)
    if cursor:
        stmt = stmt.where(Topic.id > cursor)
    result = await session.execute(stmt)
    rows = result.scalars().all()
    has_more = len(rows) > limit
    data = rows[:limit]
    return CursorPage(
        data=[TopicRead.model_validate(t) for t in data],
        next_cursor=data[-1].id if has_more and data else None,
        has_more=has_more,
    )


@router.post("/topics", response_model=TopicRead, status_code=201)
async def create_topic(
    body: TopicCreate,
    session: SessionDep,
    _auth: Annotated[User, TeacherOrAdmin],
    _idem: IdempotencyDep,
) -> TopicRead:
    section = await session.get(Section, body.section_id)
    if section is None or section.deleted_at is not None:
        raise NotFoundError("Section", body.section_id)
    topic = Topic(topic_name=body.topic_name, section_id=body.section_id)
    session.add(topic)
    await session.flush()
    await session.refresh(topic)
    return TopicRead.model_validate(topic)


@router.patch("/topics/{topic_id}", response_model=TopicRead)
async def update_topic(
    topic_id: int,
    body: TopicCreate,
    session: SessionDep,
    _auth: Annotated[User, TeacherOrAdmin],
    _idem: IdempotencyDep,
) -> TopicRead:
    topic = await session.get(Topic, topic_id)
    if topic is None or topic.deleted_at is not None:
        raise NotFoundError("Topic", topic_id)
    topic.topic_name = body.topic_name
    topic.updated_at = datetime.now(UTC)
    session.add(topic)
    await session.flush()
    return TopicRead.model_validate(topic)


@router.delete("/topics/{topic_id}", response_class=Response)
async def delete_topic(
    topic_id: int,
    session: SessionDep,
    _auth: Annotated[User, TeacherOrAdmin],
) -> Response:
    topic = await session.get(Topic, topic_id)
    if topic is None or topic.deleted_at is not None:
        raise NotFoundError("Topic", topic_id)
    topic.soft_delete()
    session.add(topic)
    return Response(status_code=204)


# ── QUESTIONS ──────────────────────────────────────────────────────────────────


@router.get("/questions", response_model=CursorPage[QuestionRead])
async def list_questions(
    session: SessionDep,
    _auth: Annotated[User, TeacherOrAdmin],
    topic_id: int | None = Query(default=None),
    cursor: int | None = Query(default=None, ge=1),
    limit: int = Query(default=20, ge=1, le=100),
) -> CursorPage[QuestionRead]:
    stmt = (
        select(Question)
        .where(Question.deleted_at.is_(None))  # type: ignore[union-attr]
        .order_by(Question.id)
        .limit(limit + 1)
    )
    if topic_id:
        stmt = stmt.where(Question.topic_id == topic_id)
    if cursor:
        stmt = stmt.where(Question.id > cursor)
    result = await session.execute(stmt)
    rows = result.scalars().all()
    has_more = len(rows) > limit
    data = rows[:limit]
    return CursorPage(
        data=[QuestionRead.model_validate(q) for q in data],
        next_cursor=data[-1].id if has_more and data else None,
        has_more=has_more,
    )


@router.post("/questions", response_model=QuestionRead, status_code=201)
async def create_question(
    body: QuestionCreate,
    session: SessionDep,
    _auth: Annotated[User, TeacherOrAdmin],
    _idem: IdempotencyDep,
) -> QuestionRead:
    from app.core.exceptions import ValidationError as VE

    topic = await session.get(Topic, body.topic_id)
    if topic is None or topic.deleted_at is not None:
        raise NotFoundError("Topic", body.topic_id)

    correct_count = sum(1 for o in body.options if o.is_correct)
    if correct_count != 1:
        raise VE("Exactly one option must be marked as correct")

    question = Question(question_text=body.question_text, topic_id=body.topic_id)
    session.add(question)
    await session.flush()

    for opt in body.options:
        option = Option(
            question_id=question.id,  # type: ignore[arg-type]
            option_text=opt.option_text,
            is_correct=opt.is_correct,
        )
        session.add(option)

    await session.flush()
    await session.refresh(question)
    return QuestionRead.model_validate(question)


@router.delete("/questions/{question_id}", response_class=Response)
async def delete_question(
    question_id: int,
    session: SessionDep,
    _auth: Annotated[User, TeacherOrAdmin],
) -> Response:
    question = await session.get(Question, question_id)
    if question is None or question.deleted_at is not None:
        raise NotFoundError("Question", question_id)
    question.soft_delete()
    session.add(question)
    return Response(status_code=204)
