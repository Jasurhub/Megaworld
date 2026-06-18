from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import Index, Numeric
from sqlmodel import Column, Field, Relationship, SQLModel

from app.models.mixins import SoftDeleteMixin, TimestampedMixin

if TYPE_CHECKING:
    from app.models.content import Topic
    from app.models.result import StudentQuestionAnswer


class Option(SQLModel, table=True):
    """Answer option for a Question."""

    __tablename__ = "options"
    __table_args__ = (Index("ix_options_question", "question_id"),)

    id: int | None = Field(default=None, primary_key=True)
    question_id: int = Field(foreign_key="questions.id", nullable=False, ondelete="CASCADE")
    option_text: str = Field(nullable=False)
    is_correct: bool = Field(default=False, nullable=False)

    # ── Relationships ──────────────────────────────────────────────────────────
    question: "Question" = Relationship(back_populates="options")
    student_answers: list["StudentQuestionAnswer"] = Relationship(back_populates="selected_option")


class Question(TimestampedMixin, SoftDeleteMixin, table=True):
    """
    A question with a dynamic difficulty_rate.

    difficulty_rate = 100 - (correct_attempts / total_attempts * 100)
    New questions start at 100.00 (hardest — no data yet).
    Updates are batched atomically via Redis + ARQ worker.
    """

    __tablename__ = "questions"
    __table_args__ = (
        Index("ix_questions_topic", "topic_id"),
        Index("ix_questions_difficulty", "difficulty_rate"),
        Index(
            "ix_questions_topic_difficulty_active",
            "topic_id",
            "difficulty_rate",
            postgresql_where="deleted_at IS NULL",
        ),
    )

    id: int | None = Field(default=None, primary_key=True)
    question_text: str = Field(nullable=False)
    topic_id: int = Field(foreign_key="topics.id", nullable=False, ondelete="CASCADE")
    difficulty_rate: Decimal = Field(
        default=Decimal("100.00"),
        sa_column=Column(Numeric(5, 2), nullable=False, server_default="100.00"),
    )
    total_attempts: int = Field(default=0, nullable=False)
    correct_attempts: int = Field(default=0, nullable=False)

    # ── Relationships ──────────────────────────────────────────────────────────
    topic: "Topic" = Relationship(back_populates="questions")
    options: list[Option] = Relationship(back_populates="question")
    student_answers: list["StudentQuestionAnswer"] = Relationship(back_populates="question")
