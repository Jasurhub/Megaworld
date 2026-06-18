from typing import TYPE_CHECKING

from sqlalchemy import Index, UniqueConstraint
from sqlmodel import Field, Relationship, SQLModel

from app.models.enums import PermissionType
from app.models.mixins import SoftDeleteMixin, TimestampedMixin

if TYPE_CHECKING:
    from app.models.user import User
    from app.models.content import Section


class TeacherSubject(SQLModel, table=True):
    """Links a teacher to a subject with a permission type."""

    __tablename__ = "teacher_subjects"
    __table_args__ = (UniqueConstraint("teacher_id", "subject_id", name="uq_teacher_subject"),)

    id: int | None = Field(default=None, primary_key=True)
    teacher_id: int = Field(foreign_key="users.id", nullable=False, ondelete="CASCADE")
    subject_id: int = Field(foreign_key="subjects.id", nullable=False, ondelete="CASCADE")
    permission_type: PermissionType = Field(
        default=PermissionType.created_by_self, nullable=False
    )

    # ── Relationships ──────────────────────────────────────────────────────────
    teacher: "User" = Relationship(back_populates="teacher_subjects")
    subject: "Subject" = Relationship(back_populates="teacher_links")


class Subject(TimestampedMixin, SoftDeleteMixin, table=True):
    """Fan (Subject) — top level of the content hierarchy."""

    __tablename__ = "subjects"
    __table_args__ = (Index("ix_subjects_creator", "created_by"),)

    id: int | None = Field(default=None, primary_key=True)
    subject_name: str = Field(max_length=255, nullable=False)
    created_by: int | None = Field(
        default=None, foreign_key="users.id", nullable=True, ondelete="SET NULL"
    )

    # ── Relationships ──────────────────────────────────────────────────────────
    creator: "User" = Relationship()
    sections: list["Section"] = Relationship(back_populates="subject")
    teacher_links: list[TeacherSubject] = Relationship(back_populates="subject")
