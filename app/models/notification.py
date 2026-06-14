"""
Notification ORM model.

Persists user alerts for budgets, goals, and monthly summaries.
"""

import enum

from sqlalchemy import String, Boolean, ForeignKey, Enum as SAEnum, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base, TimestampMixin


class NotificationType(str, enum.Enum):
    """Categories of in-app notifications."""

    BUDGET_ALERT = "budget_alert"
    GOAL_ACHIEVEMENT = "goal_achievement"
    MONTHLY_SUMMARY = "monthly_summary"


class Notification(Base, TimestampMixin):
    """Stored notification for a user."""

    __tablename__ = "notifications"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id"), nullable=False, index=True
    )
    notification_type: Mapped[NotificationType] = mapped_column(
        SAEnum(NotificationType), nullable=False
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    reference_key: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
    is_read: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    def __repr__(self) -> str:
        return (
            f"<Notification(id={self.id}, type={self.notification_type.value}, "
            f"read={self.is_read})>"
        )
