"""
Notification center controller (Controller layer).

Coordinates notification checks, history, and UI state updates.
"""

from typing import List

from PySide2.QtCore import QObject, Signal

from app.services.notification_service import NotificationService, NotificationData
from app.services.session_manager import AuthUser


class NotificationController(QObject):
    """
    MVC controller for the notification center.

    Signals:
        unread_count_changed: Emitted when unread count updates.
        new_notifications: Emitted with newly created notifications.
        notifications_updated: Emitted when the notification list changes.
    """

    unread_count_changed = Signal(int)
    new_notifications = Signal(list)
    notifications_updated = Signal()

    def __init__(
        self,
        user: AuthUser,
        service: NotificationService | None = None,
    ) -> None:
        super().__init__()
        self._user = user
        self._service = service or NotificationService()

    @property
    def user(self) -> AuthUser:
        return self._user

    def run_checks(self) -> List[NotificationData]:
        """Evaluate alert rules and emit signals for new notifications."""
        created = self._service.run_checks(self._user)
        if created:
            self.new_notifications.emit(created)
        self._emit_unread_count()
        self.notifications_updated.emit()
        return created

    def get_recent(self, limit: int = 8) -> List[NotificationData]:
        """Return recent notifications for the popup panel."""
        return self._service.list_notifications(self._user.id, limit=limit)

    def get_history(self, limit: int = 100) -> List[NotificationData]:
        """Return full notification history."""
        return self._service.list_notifications(self._user.id, limit=limit)

    def unread_count(self) -> int:
        """Return current unread notification count."""
        return self._service.count_unread(self._user.id)

    def mark_read(self, notification_id: int) -> None:
        """Mark a notification as read and refresh state."""
        self._service.mark_read(self._user.id, notification_id)
        self._emit_unread_count()
        self.notifications_updated.emit()

    def mark_all_read(self) -> int:
        """Mark all notifications as read."""
        count = self._service.mark_all_read(self._user.id)
        self._emit_unread_count()
        self.notifications_updated.emit()
        return count

    def delete(self, notification_id: int) -> bool:
        """Delete a notification from history."""
        deleted = self._service.delete(self._user.id, notification_id)
        if deleted:
            self._emit_unread_count()
            self.notifications_updated.emit()
        return deleted

    def refresh(self) -> None:
        """Refresh unread count and notify listeners."""
        self._emit_unread_count()
        self.notifications_updated.emit()

    def _emit_unread_count(self) -> None:
        self.unread_count_changed.emit(self.unread_count())
