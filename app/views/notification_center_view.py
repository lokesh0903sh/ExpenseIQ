"""
Notification center view (View layer).

Full notification history with filtering and management actions.
"""

from PySide2.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QComboBox,
    QScrollArea, QFrame, QLabel,
)
from PySide2.QtCore import Qt

from app.controllers.notification_controller import NotificationController
from app.models.notification import NotificationType
from app.services.session_manager import AuthUser
from app.widgets.section_header import SectionHeader
from app.widgets.message_banner import MessageBanner
from app.widgets.notification_item import NotificationItem
from app.utils.constants import Colors


class NotificationCenterView(QWidget):
    """
    Full notification history screen.

    Accessible from the top-bar notification popup.
    """

    def __init__(
        self,
        user: AuthUser,
        controller: NotificationController | None = None,
        parent=None,
    ) -> None:
        super().__init__(parent)
        self._user = user
        self._controller = controller or NotificationController(user)
        self._items: list[NotificationItem] = []
        self._setup_ui()
        self.refresh()

    def _setup_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(32, 24, 32, 32)
        layout.setSpacing(16)

        layout.addWidget(SectionHeader(
            "Notification Center",
            "View and manage your budget, goal, and summary alerts",
        ))

        self._banner = MessageBanner()
        layout.addWidget(self._banner)

        toolbar = QHBoxLayout()
        toolbar.setSpacing(12)

        toolbar.addWidget(self._label("Filter:"))
        self._filter_combo = QComboBox()
        self._filter_combo.addItem("All Notifications", None)
        for ntype in NotificationType:
            labels = {
                NotificationType.BUDGET_ALERT: "Budget Alerts",
                NotificationType.GOAL_ACHIEVEMENT: "Goal Achievements",
                NotificationType.MONTHLY_SUMMARY: "Monthly Summaries",
            }
            self._filter_combo.addItem(labels[ntype], ntype)
        self._filter_combo.setFixedHeight(40)
        self._filter_combo.setStyleSheet(self._input_style())
        self._filter_combo.currentIndexChanged.connect(self.refresh)
        toolbar.addWidget(self._filter_combo)

        toolbar.addStretch()

        mark_all = QPushButton("Mark All Read")
        mark_all.setFixedHeight(40)
        mark_all.setStyleSheet(self._secondary_btn_style())
        mark_all.clicked.connect(self._mark_all_read)
        toolbar.addWidget(mark_all)

        layout.addLayout(toolbar)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setStyleSheet(f"border: none; background: {Colors.BACKGROUND};")

        self._list_container = QWidget()
        self._list_container.setStyleSheet(f"background: {Colors.BACKGROUND};")
        self._list_layout = QVBoxLayout(self._list_container)
        self._list_layout.setContentsMargins(0, 0, 0, 0)
        self._list_layout.setSpacing(10)

        self._empty_label = QLabel("No notifications to display.")
        self._empty_label.setAlignment(Qt.AlignCenter)
        self._empty_label.setStyleSheet(f"color: {Colors.TEXT_MUTED}; padding: 48px;")
        self._list_layout.addWidget(self._empty_label)

        scroll.setWidget(self._list_container)
        layout.addWidget(scroll, stretch=1)

    def refresh(self) -> None:
        """Reload notification history from the controller."""
        notifications = self._controller.get_history()
        filter_type = self._filter_combo.currentData()
        if filter_type is not None:
            notifications = [
                n for n in notifications if n.notification_type == filter_type
            ]

        for item in self._items:
            item.deleteLater()
        self._items.clear()

        while self._list_layout.count():
            child = self._list_layout.takeAt(0)
            if child.widget():
                child.widget().deleteLater()

        if not notifications:
            empty = QLabel("No notifications to display.")
            empty.setAlignment(Qt.AlignCenter)
            empty.setStyleSheet(f"color: {Colors.TEXT_MUTED}; padding: 48px;")
            self._list_layout.addWidget(empty)
            return

        for notification in notifications:
            item = NotificationItem(notification, compact=False)
            item.clicked.connect(self._on_notification_clicked)
            self._items.append(item)
            self._list_layout.addWidget(item)

        self._list_layout.addStretch()

    def _on_notification_clicked(self, notification_id: int) -> None:
        self._controller.mark_read(notification_id)
        self.refresh()

    def _mark_all_read(self) -> None:
        count = self._controller.mark_all_read()
        if count:
            self._banner.show_success(f"Marked {count} notification(s) as read.")
        else:
            self._banner.show_info("All notifications are already read.")
        self.refresh()

    @staticmethod
    def _label(text: str) -> QLabel:
        lbl = QLabel(text)
        lbl.setStyleSheet(f"color: {Colors.TEXT_MUTED}; font-weight: 600;")
        return lbl

    @staticmethod
    def _input_style() -> str:
        return f"""
            QComboBox {{
                background-color: {Colors.CARD};
                border: 1px solid {Colors.BORDER};
                border-radius: 8px;
                padding: 8px 14px;
                color: {Colors.TEXT};
            }}
            QComboBox:focus {{ border-color: {Colors.PRIMARY}; }}
        """

    @staticmethod
    def _secondary_btn_style() -> str:
        return f"""
            QPushButton {{
                background-color: {Colors.CARD};
                border: 1px solid {Colors.BORDER};
                border-radius: 8px;
                color: {Colors.TEXT};
                font-weight: 600;
                padding: 0 18px;
            }}
            QPushButton:hover {{
                background-color: {Colors.HOVER};
                border-color: {Colors.PRIMARY};
            }}
        """
