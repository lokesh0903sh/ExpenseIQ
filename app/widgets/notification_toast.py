"""
Notification toast popup for new alerts.

Brief floating popup shown when a new notification is created.
"""

from PySide2.QtWidgets import QFrame, QHBoxLayout, QVBoxLayout, QLabel, QPushButton
from PySide2.QtCore import Qt, QTimer, Signal

from app.services.notification_service import NotificationData
from app.utils.constants import Colors


class NotificationToast(QFrame):
    """
    Reusable toast popup for new notification alerts.

    Auto-dismisses after a timeout. Can be clicked to open the center.

    Signals:
        clicked: Emitted when the user clicks the toast body.
        dismissed: Emitted when the toast is closed.
    """

    clicked = Signal(int)
    dismissed = Signal()

    AUTO_DISMISS_MS = 5000

    def __init__(self, notification: NotificationData, parent=None) -> None:
        super().__init__(parent)
        self._notification = notification
        self.setWindowFlags(Qt.ToolTip | Qt.FramelessWindowHint)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self._setup_ui()
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.timeout.connect(self._dismiss)

    def _setup_ui(self) -> None:
        self.setFixedWidth(360)
        self.setStyleSheet(f"""
            QFrame {{
                background-color: {Colors.CARD};
                border: 1px solid {self._notification.accent_color};
                border-left: 4px solid {self._notification.accent_color};
                border-radius: 12px;
            }}
        """)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(14, 12, 14, 12)
        layout.setSpacing(10)

        icon = QLabel(self._notification.icon)
        icon.setFixedSize(28, 28)
        icon.setAlignment(Qt.AlignCenter)
        layout.addWidget(icon)

        text_col = QVBoxLayout()
        text_col.setSpacing(2)

        title = QLabel(self._notification.title)
        title.setStyleSheet(f"color: {Colors.TEXT}; font-weight: 700; font-size: 13px;")
        text_col.addWidget(title)

        message = QLabel(self._notification.message)
        message.setWordWrap(True)
        message.setMaximumHeight(48)
        message.setStyleSheet(f"color: {Colors.TEXT_MUTED}; font-size: 12px;")
        text_col.addWidget(message)
        layout.addLayout(text_col, stretch=1)

        close_btn = QPushButton("✕")
        close_btn.setFixedSize(24, 24)
        close_btn.setCursor(Qt.PointingHandCursor)
        close_btn.setStyleSheet(f"""
            QPushButton {{
                background: transparent;
                border: none;
                color: {Colors.TEXT_MUTED};
                font-size: 12px;
            }}
            QPushButton:hover {{ color: {Colors.TEXT}; }}
        """)
        close_btn.clicked.connect(self._dismiss)
        layout.addWidget(close_btn, alignment=Qt.AlignTop)

    def show_at(self, x: int, y: int) -> None:
        """Show the toast at screen coordinates and start auto-dismiss."""
        self.move(x, y)
        self.show()
        self._timer.start(self.AUTO_DISMISS_MS)

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.LeftButton:
            self.clicked.emit(self._notification.id)
            self._dismiss()
        super().mousePressEvent(event)

    def _dismiss(self) -> None:
        self._timer.stop()
        self.hide()
        self.dismissed.emit()
        self.deleteLater()
