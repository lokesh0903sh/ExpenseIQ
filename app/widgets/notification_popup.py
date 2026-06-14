"""
Notification dropdown popup panel.

Shows recent notifications from the top-bar bell with quick actions.
"""

from PySide2.QtWidgets import (
    QFrame, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QScrollArea, QWidget,
)
from PySide2.QtCore import Signal, Qt

from app.services.notification_service import NotificationData
from app.widgets.notification_item import NotificationItem
from app.utils.constants import Colors


class NotificationPopup(QFrame):
    """
    Dropdown panel listing recent notifications.

    Signals:
        notification_clicked: Emitted with notification ID when one is selected.
        view_all_clicked: Emitted when user wants full history.
        mark_all_read_clicked: Emitted to mark all notifications read.
        closed: Emitted when the popup is dismissed.
    """

    notification_clicked = Signal(int)
    view_all_clicked = Signal()
    mark_all_read_clicked = Signal()
    closed = Signal()

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setWindowFlags(Qt.Popup | Qt.FramelessWindowHint)
        self.setFixedWidth(380)
        self.setMaximumHeight(480)
        self._items: list[NotificationItem] = []
        self._setup_ui()

    def _setup_ui(self) -> None:
        self.setStyleSheet(f"""
            QFrame {{
                background-color: {Colors.CARD};
                border: 1px solid {Colors.BORDER};
                border-radius: 12px;
            }}
        """)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        header = QFrame()
        header.setStyleSheet(f"""
            QFrame {{
                background-color: {Colors.BACKGROUND};
                border-bottom: 1px solid {Colors.BORDER};
                border-top-left-radius: 12px;
                border-top-right-radius: 12px;
            }}
        """)
        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(16, 12, 16, 12)

        title = QLabel("Notifications")
        title.setStyleSheet(f"color: {Colors.TEXT}; font-size: 15px; font-weight: 700;")
        header_layout.addWidget(title)

        self._mark_all_btn = QPushButton("Mark all read")
        self._mark_all_btn.setCursor(Qt.PointingHandCursor)
        self._mark_all_btn.setStyleSheet(f"""
            QPushButton {{
                background: transparent;
                border: none;
                color: {Colors.PRIMARY};
                font-size: 12px;
                font-weight: 600;
            }}
            QPushButton:hover {{ color: {Colors.TEXT}; }}
        """)
        self._mark_all_btn.clicked.connect(self.mark_all_read_clicked.emit)
        header_layout.addWidget(self._mark_all_btn)
        layout.addWidget(header)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setStyleSheet("border: none; background: transparent;")

        self._list_container = QWidget()
        self._list_layout = QVBoxLayout(self._list_container)
        self._list_layout.setContentsMargins(12, 12, 12, 12)
        self._list_layout.setSpacing(8)

        self._empty_label = QLabel("No notifications yet")
        self._empty_label.setAlignment(Qt.AlignCenter)
        self._empty_label.setStyleSheet(f"color: {Colors.TEXT_MUTED}; padding: 32px;")
        self._list_layout.addWidget(self._empty_label)

        scroll.setWidget(self._list_container)
        layout.addWidget(scroll, stretch=1)

        footer = QFrame()
        footer.setStyleSheet(f"""
            QFrame {{
                background-color: {Colors.BACKGROUND};
                border-top: 1px solid {Colors.BORDER};
                border-bottom-left-radius: 12px;
                border-bottom-right-radius: 12px;
            }}
        """)
        footer_layout = QHBoxLayout(footer)
        footer_layout.setContentsMargins(16, 10, 16, 10)

        view_all = QPushButton("View All History")
        view_all.setCursor(Qt.PointingHandCursor)
        view_all.setStyleSheet(f"""
            QPushButton {{
                background-color: {Colors.PRIMARY};
                border: none;
                border-radius: 8px;
                color: {Colors.TEXT};
                font-weight: 600;
                padding: 8px 16px;
            }}
            QPushButton:hover {{ background-color: {Colors.SIDEBAR_ACTIVE}; }}
        """)
        view_all.clicked.connect(self._on_view_all)
        footer_layout.addWidget(view_all, alignment=Qt.AlignCenter)
        layout.addWidget(footer)

    def set_notifications(self, notifications: list[NotificationData]) -> None:
        """Populate the popup with notification items."""
        for item in self._items:
            item.deleteLater()
        self._items.clear()

        while self._list_layout.count():
            child = self._list_layout.takeAt(0)
            if child.widget():
                child.widget().deleteLater()

        if not notifications:
            self._empty_label = QLabel("No notifications yet")
            self._empty_label.setAlignment(Qt.AlignCenter)
            self._empty_label.setStyleSheet(
                f"color: {Colors.TEXT_MUTED}; padding: 32px;"
            )
            self._list_layout.addWidget(self._empty_label)
            self._mark_all_btn.setEnabled(False)
            return

        self._mark_all_btn.setEnabled(any(not n.is_read for n in notifications))
        for notification in notifications[:8]:
            item = NotificationItem(notification, compact=True)
            item.clicked.connect(self.notification_clicked.emit)
            self._items.append(item)
            self._list_layout.addWidget(item)

        self._list_layout.addStretch()

    def _on_view_all(self) -> None:
        self.view_all_clicked.emit()
        self.hide()
        self.closed.emit()

    def show_below(self, anchor_widget) -> None:
        """Position and show the popup below an anchor widget."""
        global_pos = anchor_widget.mapToGlobal(anchor_widget.rect().bottomLeft())
        x = global_pos.x() - self.width() + anchor_widget.width()
        self.move(x, global_pos.y() + 6)
        self.show()
