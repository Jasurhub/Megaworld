from datetime import UTC, datetime
from typing import TYPE_CHECKING

import sqlalchemy as sa
from sqlalchemy import Index
from sqlmodel import Field, Relationship, SQLModel

from app.models.mixins import SoftDeleteMixin, TimestampedMixin

if TYPE_CHECKING:
    from app.models.group import Group
    from app.models.user import User
    from app.models.content import Topic
    from app.models.result import TestResult


class GroupTestTopic(SQLModel, table=True):

    __tablename__ = "group_test_topics"

    group_test_id: int = Field(
        foreign_key="group_tests.id", primary_key=True, ondelete="CASCADE"
    )
    topic_id: int = Field(foreign_key="topics.id", primary_key=True, ondelete="CASCADE")

    group_test: "GroupTest" = Relationship(back_populates="topic_links")
    topic: "Topic" = Relationship()


class GroupTest(TimestampedMixin, SoftDeleteMixin, table=True):
    """
    A test session assigned to a group by a teacher.

    Flow: create → publish → start (3-tier algo) → submit
    """

    __tablename__ = "group_tests"
    __table_args__ = (
        Index("ix_group_tests_group", "group_id"),
        Index("ix_group_tests_teacher", "teacher_id"),
        Index("ix_group_tests_time", "start_time", "end_time"),
    )

    id: int | None = Field(default=None, primary_key=True)
    group_id: int = Field(foreign_key="groups.id", nullable=False, ondelete="CASCADE")
    teacher_id: int | None = Field(
        default=None, foreign_key="users.id", nullable=True, ondelete="SET NULL"
    )
    total_questions: int = Field(default=10, nullable=False)
    start_time: datetime = Field(nullable=False, sa_type=sa.DateTime(timezone=True))
    end_time: datetime = Field(nullable=False, sa_type=sa.DateTime(timezone=True))
    duration_minutes: int = Field(nullable=False)
    is_multiple_attempts: bool = Field(default=False, nullable=False)
    is_published: bool = Field(default=False, nullable=False)

    # ── Relationships ──────────────────────────────────────────────────────────
    group: "Group" = Relationship(back_populates="group_tests")
    teacher: "User" = Relationship()
    topic_links: list[GroupTestTopic] = Relationship(back_populates="group_test")
    test_results: list["TestResult"] = Relationship(back_populates="group_test")
