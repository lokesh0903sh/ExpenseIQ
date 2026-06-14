"""
SQLAlchemy declarative base and shared model utilities.

All ORM models inherit from Base to ensure consistent metadata binding.
"""

from datetime import datetime, timezone

from sqlalchemy import DateTime
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    """Declarative base class for all ExpenseIQ ORM models."""

    pass


def utc_now() -> datetime:
    """Return the current UTC datetime (timezone-aware)."""
    return datetime.now(timezone.utc)


class TimestampMixin:
    """Mixin that adds a created_at timestamp column to models."""

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        nullable=False,
    )
