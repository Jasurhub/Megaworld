from datetime import UTC, datetime
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import Index, Numeric
import sqlalchemy as sa
from sqlmodel import Column, Field, Relationship, SQLModel

if TYPE_CHECKING:
    from app.models.user import User
    from app.models.test import GroupTest
    from app.models.question import Question, Option


class TestResult(SQLModel, table=True):
    """Aggregate result of a student's test attempt."""

    __tablename__ = "test_results"
    __table_args__ = (
        Index("ix_test_results_student", "student_id"),
        Index("ix_test_results_group_test", "group_test_id"),
        Index("ix_test_results_student_test", "student_id", "group_test_id"),
    )

    id: int | None = Field(default=None, primary_key=True)
    student_id: int = Field(foreign_key="users.id", nullable=False, ondelete="CASCADE")
    group_test_id: int = Field(foreign_key="group_tests.id", nullable=False, ondelete="CASCADE")
    score: Decimal = Field(
        sa_column=Column(Numeric(5, 2), nullable=False),
    )
    started_at: datetime = Field(default_factory=lambda: datetime.now(UTC), nullable=False, sa_type=sa.DateTime(timezone=True))
    submitted_at: datetime | None = Field(default=None, nullable=True, sa_type=sa.DateTime(timezone=True))

    # ── Relationships ──────────────────────────────────────────────────────────
    student: "User" = Relationship(back_populates="test_results")
    group_test: "GroupTest" = Relationship(back_populates="test_results")


class StudentQuestionAnswer(SQLModel, table=True):
    """One student's answer to one question within a test attempt."""

    __tablename__ = "student_question_answers"
    __table_args__ = (
        Index("ix_sqa_student_test", "student_id", "group_test_id"),
        Index("ix_sqa_question", "question_id"),
        # Composite index supporting difficulty batch lookups
        Index("ix_sqa_question_correct", "question_id", "is_correct"),
    )

    id: int | None = Field(default=None, primary_key=True)
    student_id: int = Field(foreign_key="users.id", nullable=False, ondelete="CASCADE")
    group_test_id: int = Field(foreign_key="group_tests.id", nullable=False, ondelete="CASCADE")
    question_id: int = Field(foreign_key="questions.id", nullable=False, ondelete="CASCADE")
    selected_option_id: int = Field(
        foreign_key="options.id", nullable=False, ondelete="CASCADE"
    )
    is_correct: bool = Field(nullable=False)
    answered_at: datetime = Field(default_factory=lambda: datetime.now(UTC), nullable=False, sa_type=sa.DateTime(timezone=True))

    # ── Relationships ──────────────────────────────────────────────────────────
    student: "User" = Relationship(back_populates="student_answers")
    group_test: "GroupTest" = Relationship()
    question: "Question" = Relationship(back_populates="student_answers")
    selected_option: "Option" = Relationship(back_populates="student_answers")
