"""
SQLModel models package.
Import order matters for Alembic's metadata scan — import all tables here.
"""

from app.models.mixins import SoftDeleteMixin, TimestampedMixin
from app.models.enums import UserRole, PermissionType
from app.models.user import User
from app.models.group import Group, GroupStudent
from app.models.subject import Subject, TeacherSubject
from app.models.content import Section, Topic
from app.models.question import Question, Option
from app.models.test import GroupTest, GroupTestTopic
from app.models.result import TestResult, StudentQuestionAnswer

__all__ = [
    "SoftDeleteMixin",
    "TimestampedMixin",
    "UserRole",
    "PermissionType",
    "User",
    "Group",
    "GroupStudent",
    "Subject",
    "TeacherSubject",
    "Section",
    "Topic",
    "Question",
    "Option",
    "GroupTest",
    "GroupTestTopic",
    "TestResult",
    "StudentQuestionAnswer",
]
