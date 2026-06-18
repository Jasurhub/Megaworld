from datetime import datetime, UTC

import sqlalchemy as sa
from sqlmodel import Field, SQLModel


def utc_now() -> datetime:
    return datetime.now(UTC)


class TimestampedMixin(SQLModel):
    """Adds created_at / updated_at columns automatically."""

    created_at: datetime = Field(
        default_factory=utc_now,
        nullable=False,
        index=False,
        sa_type=sa.DateTime(timezone=True),
    )
    updated_at: datetime = Field(
        default_factory=utc_now,
        nullable=False,
        sa_column_kwargs={"onupdate": utc_now},
        sa_type=sa.DateTime(timezone=True),
    )


class SoftDeleteMixin(SQLModel):
    """
    Adds deleted_at column for soft-delete pattern.
    All queries MUST filter WHERE deleted_at IS NULL.
    Hard deletes are forbidden per architecture spec.
    """

    deleted_at: datetime | None = Field(default=None, nullable=True, index=True, sa_type=sa.DateTime(timezone=True))

    def soft_delete(self) -> None:
        self.deleted_at = utc_now()

    @property
    def is_deleted(self) -> bool:
        return self.deleted_at is not None
        