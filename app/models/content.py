from typing import TYPE_CHECKING

from sqlalchemy import Index
from sqlmodel import Field, Relationship, SQLModel

from app.models.mixins import SoftDeleteMixin, TimestampedMixin

if TYPE_CHECKING:
    from app.models.subject import Subject
    from app.models.question import Question


class Topic(TimestampedMixin, SoftDeleteMixin, table=True):
    """Mavzu — 3rd level of content hierarchy (Subject → Section → Topic)."""

    __tablename__ = "topics"
    __table_args__ = (Index("ix_topics_section", "section_id"),)

    id: int | None = Field(default=None, primary_key=True)
    topic_name: str = Field(max_length=255, nullable=False)
    section_id: int = Field(foreign_key="sections.id", nullable=False, ondelete="CASCADE")

    # ── Relationships ──────────────────────────────────────────────────────────
    section: "Section" = Relationship(back_populates="topics")
    questions: list["Question"] = Relationship(back_populates="topic")


class Section(TimestampedMixin, SoftDeleteMixin, table=True):
    """Bo'lim — 2nd level of content hierarchy."""

    __tablename__ = "sections"
    __table_args__ = (Index("ix_sections_subject", "subject_id"),)

    id: int | None = Field(default=None, primary_key=True)
    section_name: str = Field(max_length=255, nullable=False)
    subject_id: int = Field(foreign_key="subjects.id", nullable=False, ondelete="CASCADE")

    # ── Relationships ──────────────────────────────────────────────────────────
    subject: "Subject" = Relationship(back_populates="sections")
    topics: list[Topic] = Relationship(back_populates="section")
