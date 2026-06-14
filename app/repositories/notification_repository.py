"""
Notification repository for persisted alert queries.
"""

from typing import List, Optional

from sqlalchemy.orm import Session

from app.models.notification import Notification
from app.repositories.base_repository import BaseRepository


class NotificationRepository(BaseRepository[Notification]):
    """Repository for notification persistence and queries."""

    def __init__(self, session: Session) -> None:
        super().__init__(session, Notification)

    def list_for_user(
        self,
        user_id: int,
        *,
        limit: int = 50,
        unread_only: bool = False,
    ) -> List[Notification]:
        """Return notifications for a user, newest first."""
        q = (
            self._session.query(Notification)
            .filter(Notification.user_id == user_id)
            .order_by(Notification.created_at.desc())
        )
        if unread_only:
            q = q.filter(Notification.is_read.is_(False))
        return list(q.limit(limit).all())

    def count_unread(self, user_id: int) -> int:
        """Return the number of unread notifications."""
        return (
            self._session.query(Notification)
            .filter(
                Notification.user_id == user_id,
                Notification.is_read.is_(False),
            )
            .count()
        )

    def get_for_user(self, user_id: int, notification_id: int) -> Optional[Notification]:
        """Retrieve a single notification belonging to a user."""
        return (
            self._session.query(Notification)
            .filter(
                Notification.id == notification_id,
                Notification.user_id == user_id,
            )
            .first()
        )

    def exists_by_reference(self, user_id: int, reference_key: str) -> bool:
        """Check whether a notification with the reference key already exists."""
        return (
            self._session.query(Notification.id)
            .filter(
                Notification.user_id == user_id,
                Notification.reference_key == reference_key,
            )
            .first()
            is not None
        )

    def mark_read(self, user_id: int, notification_id: int) -> bool:
        """Mark a notification as read. Returns True if updated."""
        notification = self.get_for_user(user_id, notification_id)
        if notification is None:
            return False
        notification.is_read = True
        self._session.flush()
        return True

    def mark_all_read(self, user_id: int) -> int:
        """Mark all notifications as read. Returns count updated."""
        notifications = (
            self._session.query(Notification)
            .filter(
                Notification.user_id == user_id,
                Notification.is_read.is_(False),
            )
            .all()
        )
        for notification in notifications:
            notification.is_read = True
        self._session.flush()
        return len(notifications)

    def delete_for_user(self, user_id: int, notification_id: int) -> bool:
        """Delete a notification belonging to a user."""
        notification = self.get_for_user(user_id, notification_id)
        if notification is None:
            return False
        self.delete(notification)
        return True
