"""
initial schema — all 13 tables

Revision ID: 0001_initial_schema
Revises:
Create Date: 2026-06-03
"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql


# revision identifiers
revision: str = "0001_initial_schema"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # ── ENUM types ─────────────────────────────────────────────────────────────
    user_role = postgresql.ENUM(
        "admin",
        "teacher",
        "student",
        name="userrole",
        create_type=False,
    )
    user_role.create(op.get_bind(), checkfirst=True)

    permission_type = postgresql.ENUM(
        "created_by_self",
        "assigned_by_admin",
        name="permissiontype",
        create_type=False,
    )
    permission_type.create(op.get_bind(), checkfirst=True)

    # ── users ──────────────────────────────────────────────────────────────────
    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("email", sa.String(255), nullable=False, unique=True),
        sa.Column("password_hash", sa.String(255), nullable=False),
        sa.Column(
            "role",
            user_role,
            nullable=False,
            server_default="student",
        ),
        sa.Column("parent_phone", sa.String(50), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_users_email", "users", ["email"])
    op.create_index("ix_users_role", "users", ["role"])
    op.create_index(
        "ix_users_email_active",
        "users",
        ["email"],
        postgresql_where=sa.text("deleted_at IS NULL"),
    )

    # ── groups ─────────────────────────────────────────────────────────────────
    op.create_table(
        "groups",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("group_name", sa.String(255), nullable=False),
        sa.Column(
            "created_by_teacher_id",
            sa.Integer(),
            sa.ForeignKey("users.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_groups_teacher", "groups", ["created_by_teacher_id"])
    op.create_index("ix_groups_active", "groups", ["deleted_at"])

    # ── group_students ─────────────────────────────────────────────────────────
    op.create_table(
        "group_students",
        sa.Column(
            "group_id",
            sa.Integer(),
            sa.ForeignKey("groups.id", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column(
            "student_id",
            sa.Integer(),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column("joined_at", sa.DateTime(timezone=True), nullable=False),
    )

    # ── subjects ───────────────────────────────────────────────────────────────
    op.create_table(
        "subjects",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("subject_name", sa.String(255), nullable=False),
        sa.Column(
            "created_by",
            sa.Integer(),
            sa.ForeignKey("users.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_subjects_creator", "subjects", ["created_by"])

    # ── teacher_subjects ───────────────────────────────────────────────────────
    op.create_table(
        "teacher_subjects",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column(
            "teacher_id",
            sa.Integer(),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "subject_id",
            sa.Integer(),
            sa.ForeignKey("subjects.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "permission_type",
            permission_type,
            nullable=False,
            server_default="created_by_self",
        ),
        sa.UniqueConstraint("teacher_id", "subject_id", name="uq_teacher_subject"),
    )

    # ── sections ───────────────────────────────────────────────────────────────
    op.create_table(
        "sections",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("section_name", sa.String(255), nullable=False),
        sa.Column(
            "subject_id",
            sa.Integer(),
            sa.ForeignKey("subjects.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_sections_subject", "sections", ["subject_id"])

    # ── topics ─────────────────────────────────────────────────────────────────
    op.create_table(
        "topics",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("topic_name", sa.String(255), nullable=False),
        sa.Column(
            "section_id",
            sa.Integer(),
            sa.ForeignKey("sections.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_topics_section", "topics", ["section_id"])

    # ── questions ──────────────────────────────────────────────────────────────
    op.create_table(
        "questions",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("question_text", sa.Text(), nullable=False),
        sa.Column(
            "topic_id",
            sa.Integer(),
            sa.ForeignKey("topics.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "difficulty_rate",
            sa.Numeric(5, 2),
            nullable=False,
            server_default="100.00",
        ),
        sa.Column("total_attempts", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("correct_attempts", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_questions_topic", "questions", ["topic_id"])
    op.create_index("ix_questions_difficulty", "questions", ["difficulty_rate"])
    op.create_index(
        "ix_questions_topic_difficulty_active",
        "questions",
        ["topic_id", "difficulty_rate"],
        postgresql_where=sa.text("deleted_at IS NULL"),
    )
    op.create_index(
        "ix_questions_text_gin",
        "questions",
        [sa.text("to_tsvector('english', question_text)")],
        postgresql_using="gin",
    )

    # ── options ────────────────────────────────────────────────────────────────
    op.create_table(
        "options",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column(
            "question_id",
            sa.Integer(),
            sa.ForeignKey("questions.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("option_text", sa.Text(), nullable=False),
        sa.Column("is_correct", sa.Boolean(), nullable=False, server_default="false"),
    )
    op.create_index("ix_options_question", "options", ["question_id"])

    # ── group_tests ────────────────────────────────────────────────────────────
    op.create_table(
        "group_tests",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column(
            "group_id",
            sa.Integer(),
            sa.ForeignKey("groups.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "teacher_id",
            sa.Integer(),
            sa.ForeignKey("users.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("total_questions", sa.Integer(), nullable=False, server_default="10"),
        sa.Column("start_time", sa.DateTime(timezone=True), nullable=False),
        sa.Column("end_time", sa.DateTime(timezone=True), nullable=False),
        sa.Column("duration_minutes", sa.Integer(), nullable=False),
        sa.Column(
            "is_multiple_attempts",
            sa.Boolean(),
            nullable=False,
            server_default="false",
        ),
        sa.Column("is_published", sa.Boolean(), nullable=False, server_default="false"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_group_tests_group", "group_tests", ["group_id"])
    op.create_index("ix_group_tests_teacher", "group_tests", ["teacher_id"])
    op.create_index("ix_group_tests_time", "group_tests", ["start_time", "end_time"])

    # ── group_test_topics ──────────────────────────────────────────────────────
    op.create_table(
        "group_test_topics",
        sa.Column(
            "group_test_id",
            sa.Integer(),
            sa.ForeignKey("group_tests.id", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column(
            "topic_id",
            sa.Integer(),
            sa.ForeignKey("topics.id", ondelete="CASCADE"),
            primary_key=True,
        ),
    )

    # ── test_results ───────────────────────────────────────────────────────────
    op.create_table(
        "test_results",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column(
            "student_id",
            sa.Integer(),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "group_test_id",
            sa.Integer(),
            sa.ForeignKey("group_tests.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("score", sa.Numeric(5, 2), nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("submitted_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_test_results_student", "test_results", ["student_id"])
    op.create_index("ix_test_results_group_test", "test_results", ["group_test_id"])
    op.create_index(
        "ix_test_results_student_test",
        "test_results",
        ["student_id", "group_test_id"],
    )

    # ── student_question_answers ───────────────────────────────────────────────
    op.create_table(
        "student_question_answers",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column(
            "student_id",
            sa.Integer(),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "group_test_id",
            sa.Integer(),
            sa.ForeignKey("group_tests.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "question_id",
            sa.Integer(),
            sa.ForeignKey("questions.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "selected_option_id",
            sa.Integer(),
            sa.ForeignKey("options.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("is_correct", sa.Boolean(), nullable=False),
        sa.Column("answered_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index(
        "ix_sqa_student_test",
        "student_question_answers",
        ["student_id", "group_test_id"],
    )
    op.create_index("ix_sqa_question", "student_question_answers", ["question_id"])
    op.create_index(
        "ix_sqa_question_correct",
        "student_question_answers",
        ["question_id", "is_correct"],
    )


def downgrade() -> None:
    op.drop_table("student_question_answers")
    op.drop_table("test_results")
    op.drop_table("group_test_topics")
    op.drop_table("group_tests")
    op.drop_table("options")
    op.drop_table("questions")
    op.drop_table("topics")
    op.drop_table("sections")
    op.drop_table("teacher_subjects")
    op.drop_table("subjects")
    op.drop_table("group_students")
    op.drop_table("groups")
    op.drop_table("users")

    permission_type = postgresql.ENUM(name="permissiontype")
    user_role = postgresql.ENUM(name="userrole")
    permission_type.drop(op.get_bind(), checkfirst=True)
    user_role.drop(op.get_bind(), checkfirst=True)