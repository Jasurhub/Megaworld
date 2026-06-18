from typing import TYPE_CHECKING
from datetime import datetime, UTC

import sqlalchemy as sa
from sqlalchemy import Index
from sqlmodel import Field, Relationship, SQLModel

from app.models.enums import UserRole
from app.models.mixins import SoftDeleteMixin, TimestampedMixin

if TYPE_CHECKING:
    from app.models.group import Group, GroupStudent
    from app.models.subject import Subject, TeacherSubject
    from app.models.result import TestResult, StudentQuestionAnswer


class User(TimestampedMixin, SoftDeleteMixin, table=True):
    __tablename__ = "users"
    __table_args__ = (
        Index("ix_users_email_active", "email", postgresql_where=sa.text("deleted_at IS NULL")),
        Index("ix_users_role", "role"),
    )

    id: int | None = Field(default=None, primary_key=True)
    name: str = Field(max_length=255, nullable=False)
    email: str = Field(max_length=255, nullable=False, unique=True, index=True)
    password_hash: str = Field(max_length=255, nullable=False)
    role: UserRole = Field(default=UserRole.student, nullable=False)
    parent_phone: str | None = Field(default=None, max_length=50, nullable=True)

    created_groups: list["Group"] = Relationship(back_populates="created_by_teacher")
    teacher_subjects: list["TeacherSubject"] = Relationship(back_populates="teacher")
    group_memberships: list["GroupStudent"] = Relationship(back_populates="student")
    test_results: list["TestResult"] = Relationship(back_populates="student")
    student_answers: list["StudentQuestionAnswer"] = Relationship(back_populates="student")