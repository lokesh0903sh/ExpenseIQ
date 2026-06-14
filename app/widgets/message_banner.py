"""
Reusable message banner for success, error, and info feedback.
"""

from PySide2.QtWidgets import QFrame, QHBoxLayout, QLabel
from PySide2.QtCore import Qt

from app.utils.constants import Colors


class MessageBanner(QFrame):
    """
    Dismissible-style banner for displaying form feedback messages.

    Supports success, error, and info variants with matching colors.
    """

    STYLES = {
        "success": (Colors.SUCCESS, "rgba(34, 197, 94, 0.12)"),
        "error": (Colors.DANGER, "rgba(239, 68, 68, 0.12)"),
        "info": (Colors.PRIMARY, "rgba(59, 130, 246, 0.12)"),
    }

    ICONS = {
        "success": "✓",
        "error": "✕",
        "info": "ℹ",
    }

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setVisible(False)
        self._setup_ui()

    def _setup_ui(self) -> None:
        layout = QHBoxLayout(self)
        layout.setContentsMargins(14, 10, 14, 10)
        layout.setSpacing(10)

        self._icon = QLabel()
        self._icon.setFixedWidth(16)
        layout.addWidget(self._icon)

        self._message = QLabel()
        self._message.setWordWrap(True)
        layout.addWidget(self._message, stretch=1)

    def show_message(self, message: str, variant: str = "info") -> None:
        """
        Display a message banner.

        Args:
            message: Text to display.
            variant: One of 'success', 'error', or 'info'.
        """
        color, bg = self.STYLES.get(variant, self.STYLES["info"])
        icon = self.ICONS.get(variant, "ℹ")

        self._icon.setText(icon)
        self._icon.setStyleSheet(f"color: {color}; font-weight: 700; font-size: 14px;")
        self._message.setText(message)
        self._message.setStyleSheet(f"color: {color}; font-size: 13px;")
        self.setStyleSheet(f"""
            QFrame {{
                background-color: {bg};
                border: 1px solid {color};
                border-radius: 8px;
            }}
        """)
        self.setVisible(True)

    def show_success(self, message: str) -> None:
        """Display a success message."""
        self.show_message(message, "success")

    def show_error(self, message: str) -> None:
        """Display an error message."""
        self.show_message(message, "error")

    def show_info(self, message: str) -> None:
        """Display an informational message."""
        self.show_message(message, "info")

    def hide_message(self) -> None:
        """Hide the banner."""
        self.setVisible(False)
        self._message.clear()
