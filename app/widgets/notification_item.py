"""
Reusable notification item widget.

Displays a single notification with type icon, title, message, and timestamp.
"""

from PySide2.QtWidgets import QFrame, QHBoxLayout, QVBoxLayout, QLabel
from PySide2.QtCore import Signal, Qt

from app.services.notification_service import NotificationData
from app.utils.constants import Colors


class NotificationItem(QFrame):
    """
    Reusable card for a single notification in lists and popups.

    Signals:
        clicked: Emitted when the user selects this notification.
    """

    clicked = Signal(int)

    def __init__(
        self,
        notification: NotificationData,
        *,
        compact: bool = False,
        parent=None,
    ) -> None:
        super().__init__(parent)
        self._notification = notification
        self._compact = compact
        self.setCursor(Qt.PointingHandCursor)
        self._setup_ui()
        self._apply_style()

    def _setup_ui(self) -> None:
        layout = QHBoxLayout(self)
        layout.setContentsMargins(12, 10, 12, 10)
        layout.setSpacing(12)

        icon = QLabel(self._notification.icon)
        icon.setFixedSize(32, 32)
        icon.setAlignment(Qt.AlignCenter)
        icon.setStyleSheet(f"""
            background-color: rgba(255, 255, 255, 0.05);
            border-radius: 16px;
            font-size: 16px;
        """)
        layout.addWidget(icon)

        text_col = QVBoxLayout()
        text_col.setSpacing(2)

        header = QHBoxLayout()
        title = QLabel(self._notification.title)
        title.setStyleSheet(f"""
            color: {Colors.TEXT};
            font-size: {'13px' if self._compact else '14px'};
            font-weight: 700;
        """)
        header.addWidget(title, stretch=1)

        time_lbl = QLabel(self._notification.time_ago)
        time_lbl.setStyleSheet(f"color: {Colors.TEXT_MUTED}; font-size: 11px;")
        header.addWidget(time_lbl)
        text_col.addLayout(header)

        message = QLabel(self._notification.message)
        message.setWordWrap(True)
        max_lines = 2 if self._compact else 4
        message.setStyleSheet(f"""
            color: {Colors.TEXT_MUTED};
            font-size: 12px;
        """)
        if self._compact:
            message.setMaximumHeight(36)
        text_col.addWidget(message)

        if not self._compact:
            type_lbl = QLabel(self._notification.type_label)
            type_lbl.setStyleSheet(f"""
                color: {self._notification.accent_color};
                font-size: 11px;
                font-weight: 600;
            """)
            text_col.addWidget(type_lbl)

        layout.addLayout(text_col, stretch=1)

        if not self._notification.is_read:
            dot = QLabel("●")
            dot.setStyleSheet(f"color: {Colors.PRIMARY}; font-size: 10px;")
            layout.addWidget(dot, alignment=Qt.AlignTop)

    def _apply_style(self) -> None:
        bg = Colors.CARD if self._notification.is_read else Colors.HOVER
        border = Colors.BORDER
        if not self._notification.is_read:
            border = self._notification.accent_color

        self.setStyleSheet(f"""
            QFrame {{
                background-color: {bg};
                border: 1px solid {border};
                border-radius: 10px;
            }}
            QFrame:hover {{
                background-color: {Colors.HOVER};
                border-color: {Colors.PRIMARY};
            }}
        """)

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.LeftButton:
            self.clicked.emit(self._notification.id)
        super().mousePressEvent(event)

    def update_notification(self, notification: NotificationData) -> None:
        """Refresh display when notification state changes."""
        self._notification = notification
        while self.layout().count():
            item = self.layout().takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        self._setup_ui()
        self._apply_style()

    @property
    def notification_id(self) -> int:
        return self._notification.id
