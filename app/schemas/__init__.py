"""
Pydantic v2 schemas for auth, pagination, and error responses.
All schemas use ConfigDict(strict=True) for maximum type safety.
"""
from __future__ import annotations

from datetime import datetime
from typing import Any, Generic, TypeVar

from pydantic import BaseModel, ConfigDict, EmailStr, Field

# ── Generic cursor pagination ──────────────────────────────────────────────────

T = TypeVar("T")


class CursorPage(BaseModel, Generic[T]):
    model_config = ConfigDict(strict=True)

    data: list[T]
    next_cursor: int | None = None
    has_more: bool = False


# ── Error envelope ─────────────────────────────────────────────────────────────


class ErrorDetail(BaseModel):
    model_config = ConfigDict(strict=True)

    field: str
    message: str
    type: str


class ErrorBody(BaseModel):
    model_config = ConfigDict(strict=True)

    code: str
    message: str
    details: list[ErrorDetail] = Field(default_factory=list)
    request_id: str


class ErrorResponse(BaseModel):
    model_config = ConfigDict(strict=True)

    error: ErrorBody


# ── Auth schemas ───────────────────────────────────────────────────────────────


class LoginRequest(BaseModel):
    model_config = ConfigDict(strict=True)

    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class TokenResponse(BaseModel):
    model_config = ConfigDict(strict=True)

    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int  # seconds


class RefreshRequest(BaseModel):
    model_config = ConfigDict(strict=True)

    refresh_token: str


class AccessTokenResponse(BaseModel):
    model_config = ConfigDict(strict=True)

    access_token: str
    token_type: str = "bearer"
    expires_in: int


# ── User schemas ───────────────────────────────────────────────────────────────


class UserCreate(BaseModel):
    model_config = ConfigDict(strict=True)

    name: str = Field(min_length=2, max_length=255)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    role: str = Field(default="student", pattern="^(admin|teacher|student)$")
    parent_phone: str | None = Field(default=None, max_length=50)


class UserRead(BaseModel):
    model_config = ConfigDict(strict=True, from_attributes=True)

    id: int
    name: str
    email: str
    role: str
    parent_phone: str | None
    created_at: datetime
    deleted_at: datetime | None


class UserUpdate(BaseModel):
    model_config = ConfigDict(strict=True)

    name: str | None = Field(default=None, min_length=2, max_length=255)
    parent_phone: str | None = Field(default=None, max_length=50)


# ── Group schemas ──────────────────────────────────────────────────────────────


class GroupCreate(BaseModel):
    model_config = ConfigDict(strict=True)

    group_name: str = Field(min_length=2, max_length=255)


class GroupRead(BaseModel):
    model_config = ConfigDict(strict=True, from_attributes=True)

    id: int
    group_name: str
    created_by_teacher_id: int | None
    created_at: datetime
    deleted_at: datetime | None


# ── Subject / Section / Topic schemas ─────────────────────────────────────────


class SubjectCreate(BaseModel):
    model_config = ConfigDict(strict=True)

    subject_name: str = Field(min_length=2, max_length=255)


class SubjectRead(BaseModel):
    model_config = ConfigDict(strict=True, from_attributes=True)

    id: int
    subject_name: str
    created_by: int | None
    created_at: datetime


class SectionCreate(BaseModel):
    model_config = ConfigDict(strict=True)

    section_name: str = Field(min_length=2, max_length=255)
    subject_id: int


class SectionRead(BaseModel):
    model_config = ConfigDict(strict=True, from_attributes=True)

    id: int
    section_name: str
    subject_id: int
    created_at: datetime


class TopicCreate(BaseModel):
    model_config = ConfigDict(strict=True)

    topic_name: str = Field(min_length=2, max_length=255)
    section_id: int


class TopicRead(BaseModel):
    model_config = ConfigDict(strict=True, from_attributes=True)

    id: int
    topic_name: str
    section_id: int
    created_at: datetime


# ── Question / Option schemas ──────────────────────────────────────────────────


class OptionCreate(BaseModel):
    model_config = ConfigDict(strict=True)

    option_text: str = Field(min_length=1)
    is_correct: bool = False


class OptionRead(BaseModel):
    model_config = ConfigDict(strict=True, from_attributes=True)

    id: int
    option_text: str
    is_correct: bool


class QuestionCreate(BaseModel):
    model_config = ConfigDict(strict=True)

    question_text: str = Field(min_length=5)
    topic_id: int
    options: list[OptionCreate] = Field(min_length=2, max_length=6)


class QuestionRead(BaseModel):
    model_config = ConfigDict(strict=True, from_attributes=True)

    id: int
    question_text: str
    topic_id: int
    difficulty_rate: float
    total_attempts: int
    correct_attempts: int
    options: list[OptionRead] = Field(default_factory=list)
    created_at: datetime


# ── Test schemas ───────────────────────────────────────────────────────────────


class GroupTestCreate(BaseModel):
    model_config = ConfigDict(strict=True)

    group_id: int
    topic_ids: list[int] = Field(min_length=1)
    total_questions: int = Field(ge=1, le=200)
    start_time: datetime
    end_time: datetime
    duration_minutes: int = Field(ge=1, le=480)
    is_multiple_attempts: bool = False


class GroupTestRead(BaseModel):
    model_config = ConfigDict(strict=True, from_attributes=True)

    id: int
    group_id: int
    teacher_id: int | None
    total_questions: int
    start_time: datetime
    end_time: datetime
    duration_minutes: int
    is_multiple_attempts: bool
    is_published: bool
    created_at: datetime


class TestSubmission(BaseModel):
    model_config = ConfigDict(strict=True)

    answers: list[AnswerItem]


class AnswerItem(BaseModel):
    model_config = ConfigDict(strict=True)

    question_id: int
    selected_option_id: int


# Fix forward reference
TestSubmission.model_rebuild()


# ── Analytics schemas ──────────────────────────────────────────────────────────


class StudentAnalytics(BaseModel):
    model_config = ConfigDict(strict=True, from_attributes=True)

    student_id: int
    total_tests: int
    avg_score: float
    best_score: float
    worst_score: float
