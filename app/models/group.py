from datetime import UTC, datetime
from typing import TYPE_CHECKING

import sqlalchemy as sa
from sqlalchemy import Index
from sqlmodel import Field, Relationship, SQLModel

from app.models.mixins import SoftDeleteMixin, TimestampedMixin

if TYPE_CHECKING:
    from app.models.test import GroupTest
    from app.models.user import User


class GroupStudent(SQLModel, table=True):
    """Association table: Student ↔ Group (many-to-many)."""

    __tablename__ = "group_students"

    group_id: int = Field(foreign_key="groups.id", primary_key=True, ondelete="CASCADE")
    student_id: int = Field(foreign_key="users.id", primary_key=True, ondelete="CASCADE")
    joined_at: datetime = Field(default_factory=lambda: datetime.now(UTC), nullable=False, sa_type=sa.DateTime(timezone=True))

    # ── Relationships ──────────────────────────────────────────────────────────
    group: "Group" = Relationship(back_populates="student_links")
    student: "User" = Relationship(back_populates="group_memberships")


class Group(TimestampedMixin, SoftDeleteMixin, table=True):
    """
    A teaching group — created by a teacher, contains students.
    """

    __tablename__ = "groups"
    __table_args__ = (
        Index("ix_groups_teacher", "created_by_teacher_id"),
        Index("ix_groups_active", "deleted_at"),
    )

    id: int | None = Field(default=None, primary_key=True)
    group_name: str = Field(max_length=255, nullable=False)
    created_by_teacher_id: int | None = Field(
        default=None, foreign_key="users.id", nullable=True, ondelete="SET NULL"
    )

    # ── Relationships ──────────────────────────────────────────────────────────
    created_by_teacher: "User" = Relationship(back_populates="created_groups")
    student_links: list[GroupStudent] = Relationship(back_populates="group")
    group_tests: list["GroupTest"] = Relationship(back_populates="group")
