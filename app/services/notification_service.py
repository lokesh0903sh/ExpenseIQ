"""
Notification service.

Creates, queries, and triggers budget, goal, and monthly summary alerts.
"""

import logging
from dataclasses import dataclass
from datetime import datetime
from typing import List, Optional

from app.database.session import session_scope
from app.models.notification import Notification, NotificationType
from app.repositories.notification_repository import NotificationRepository
from app.services.budget_service import BudgetService
from app.services.goal_service import GoalService
from app.services.dashboard_service import DashboardService
from app.services.session_manager import AuthUser
from app.utils.formatters import format_currency

logger = logging.getLogger(__name__)


@dataclass
class NotificationData:
    """Notification record for the UI layer."""

    id: int
    user_id: int
    notification_type: NotificationType
    title: str
    message: str
    reference_key: str
    is_read: bool
    created_at: datetime

    @property
    def type_label(self) -> str:
        labels = {
            NotificationType.BUDGET_ALERT: "Budget Alert",
            NotificationType.GOAL_ACHIEVEMENT: "Goal Achievement",
            NotificationType.MONTHLY_SUMMARY: "Monthly Summary",
        }
        return labels[self.notification_type]

    @property
    def icon(self) -> str:
        icons = {
            NotificationType.BUDGET_ALERT: "⚠",
            NotificationType.GOAL_ACHIEVEMENT: "🎉",
            NotificationType.MONTHLY_SUMMARY: "📊",
        }
        return icons[self.notification_type]

    @property
    def accent_color(self) -> str:
        colors = {
            NotificationType.BUDGET_ALERT: "#F59E0B",
            NotificationType.GOAL_ACHIEVEMENT: "#22C55E",
            NotificationType.MONTHLY_SUMMARY: "#3B82F6",
        }
        return colors[self.notification_type]

    @property
    def time_ago(self) -> str:
        delta = datetime.now(self.created_at.tzinfo) - self.created_at
        minutes = int(delta.total_seconds() // 60)
        if minutes < 1:
            return "Just now"
        if minutes < 60:
            return f"{minutes}m ago"
        hours = minutes // 60
        if hours < 24:
            return f"{hours}h ago"
        days = hours // 24
        if days < 7:
            return f"{days}d ago"
        return self.created_at.strftime("%d %b %Y")


class NotificationService:
    """
    Business logic for the notification center.

    Persists alerts and evaluates budget, goal, and monthly summary triggers.
    """

    def __init__(
        self,
        budget_service: Optional[BudgetService] = None,
        goal_service: Optional[GoalService] = None,
        dashboard_service: Optional[DashboardService] = None,
    ) -> None:
        self._budget_service = budget_service or BudgetService()
        self._goal_service = goal_service or GoalService()
        self._dashboard_service = dashboard_service or DashboardService()

    def list_notifications(
        self,
        user_id: int,
        *,
        limit: int = 50,
        unread_only: bool = False,
    ) -> List[NotificationData]:
        """Return stored notifications for a user."""
        with session_scope() as session:
            repo = NotificationRepository(session)
            return [self._to_data(n) for n in repo.list_for_user(
                user_id, limit=limit, unread_only=unread_only
            )]

    def count_unread(self, user_id: int) -> int:
        """Return unread notification count."""
        with session_scope() as session:
            repo = NotificationRepository(session)
            return repo.count_unread(user_id)

    def mark_read(self, user_id: int, notification_id: int) -> bool:
        """Mark a single notification as read."""
        with session_scope() as session:
            repo = NotificationRepository(session)
            return repo.mark_read(user_id, notification_id)

    def mark_all_read(self, user_id: int) -> int:
        """Mark all notifications as read."""
        with session_scope() as session:
            repo = NotificationRepository(session)
            return repo.mark_all_read(user_id)

    def delete(self, user_id: int, notification_id: int) -> bool:
        """Delete a notification."""
        with session_scope() as session:
            repo = NotificationRepository(session)
            return repo.delete_for_user(user_id, notification_id)

    def run_checks(self, user: AuthUser) -> List[NotificationData]:
        """
        Evaluate all alert rules and return newly created notifications.

        Called on startup and after relevant data changes.
        """
        created: List[NotificationData] = []
        created.extend(self.check_budget_alerts(user))
        created.extend(self.check_goal_achievements(user))
        created.extend(self.check_monthly_summary(user))
        return created

    def check_budget_alerts(self, user: AuthUser) -> List[NotificationData]:
        """Create notifications for budgets at warning or danger thresholds."""
        now = datetime.now()
        budgets = self._budget_service.list_with_progress(
            user.id, now.month, now.year
        )
        created: List[NotificationData] = []

        for budget in budgets:
            if budget.status not in ("warning", "danger"):
                continue

            reference_key = f"budget:{budget.id}:{budget.status}"
            title = (
                "Budget Exceeded"
                if budget.status == "danger"
                else "Budget Warning"
            )
            if budget.status == "danger":
                message = (
                    f"{budget.category_name} budget exceeded! "
                    f"Spent {budget.spent_display} of {budget.amount_display} "
                    f"for {budget.period_label}."
                )
            else:
                message = (
                    f"{budget.category_name} is at "
                    f"{budget.progress_percentage:.0f}% of its budget "
                    f"({budget.spent_display} of {budget.amount_display}) "
                    f"for {budget.period_label}."
                )

            notification = self._create_if_new(
                user.id,
                NotificationType.BUDGET_ALERT,
                title,
                message,
                reference_key,
            )
            if notification:
                created.append(notification)

        return created

    def check_goal_achievements(self, user: AuthUser) -> List[NotificationData]:
        """Create notifications for newly completed savings goals."""
        created: List[NotificationData] = []
        for goal in self._goal_service.get_all():
            if not goal.is_completed:
                continue

            reference_key = f"goal:{goal.id}:achieved"
            title = "Goal Achieved!"
            message = (
                f"Congratulations! You've achieved your '{goal.name}' "
                f"savings goal of {goal.target_display}."
            )
            notification = self._create_if_new(
                user.id,
                NotificationType.GOAL_ACHIEVEMENT,
                title,
                message,
                reference_key,
            )
            if notification:
                created.append(notification)

        return created

    def check_monthly_summary(self, user: AuthUser) -> List[NotificationData]:
        """Create a monthly summary notification once per month."""
        now = datetime.now()
        metrics = self._dashboard_service.get_metrics(
            user.id, month=now.month, year=now.year
        )
        if not metrics.has_data:
            return []

        reference_key = f"monthly:{now.year}:{now.month}"
        title = f"Monthly Summary — {metrics.month_label}"
        message = (
            f"Income: {format_currency(metrics.monthly_income)} · "
            f"Expenses: {format_currency(metrics.monthly_expense)} · "
            f"Savings: {format_currency(metrics.savings)} "
            f"({metrics.savings_rate:.1f}% rate)"
        )

        notification = self._create_if_new(
            user.id,
            NotificationType.MONTHLY_SUMMARY,
            title,
            message,
            reference_key,
        )
        return [notification] if notification else []

    def _create_if_new(
        self,
        user_id: int,
        notification_type: NotificationType,
        title: str,
        message: str,
        reference_key: str,
    ) -> Optional[NotificationData]:
        """Persist a notification if the reference key does not already exist."""
        with session_scope() as session:
            repo = NotificationRepository(session)
            if repo.exists_by_reference(user_id, reference_key):
                return None

            entity = Notification(
                user_id=user_id,
                notification_type=notification_type,
                title=title,
                message=message,
                reference_key=reference_key,
                is_read=False,
            )
            repo.add(entity)
            return self._to_data(entity)

    @staticmethod
    def _to_data(notification: Notification) -> NotificationData:
        return NotificationData(
            id=notification.id,
            user_id=notification.user_id,
            notification_type=notification.notification_type,
            title=notification.title,
            message=notification.message,
            reference_key=notification.reference_key,
            is_read=notification.is_read,
            created_at=notification.created_at,
        )
