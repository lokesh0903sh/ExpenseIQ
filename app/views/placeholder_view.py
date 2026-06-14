"""
Placeholder view for modules not yet implemented.

Used for navigation items that will be built in future phases.
"""

from PySide2.QtWidgets import QWidget, QVBoxLayout, QLabel, QFrame
from PySide2.QtCore import Qt

from app.utils.constants import Colors


# Human-readable titles for each view key
VIEW_TITLES = {
    "transactions": "Transactions",
    "categories": "Categories",
    "budgets": "Budgets",
    "goals": "Savings Goals",
    "analytics": "Analytics",
    "ai_assistant": "AI Assistant",
    "reports": "Reports",
    "settings": "Settings",
}


class PlaceholderView(QWidget):
    """
    Generic placeholder screen for unimplemented modules.

    Displays the module name and a coming-soon message.
    """

    def __init__(self, view_key: str, parent=None) -> None:
        super().__init__(parent)
        self._view_key = view_key
        self._title = VIEW_TITLES.get(view_key, view_key.replace("_", " ").title())
        self._setup_ui()

    def _setup_ui(self) -> None:
        """Build the placeholder layout."""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(32, 24, 32, 32)

        frame = QFrame()
        frame.setObjectName("card")
        frame.setStyleSheet(f"""
            QFrame#card {{
                background-color: {Colors.CARD};
                border: 1px solid {Colors.BORDER};
                border-radius: 12px;
            }}
        """)

        inner = QVBoxLayout(frame)
        inner.setContentsMargins(48, 48, 48, 48)
        inner.setAlignment(Qt.AlignCenter)
        inner.setSpacing(12)

        title = QLabel(self._title)
        title.setAlignment(Qt.AlignCenter)
        title.setStyleSheet(f"""
            font-size: 24px;
            font-weight: 700;
            color: {Colors.TEXT};
        """)
        inner.addWidget(title)

        badge = QLabel("Coming in a future phase")
        badge.setAlignment(Qt.AlignCenter)
        badge.setStyleSheet(f"""
            color: {Colors.PRIMARY};
            font-size: 13px;
            font-weight: 600;
            background-color: {Colors.HOVER};
            border-radius: 12px;
            padding: 6px 16px;
        """)
        inner.addWidget(badge, alignment=Qt.AlignCenter)

        layout.addWidget(frame, stretch=1)

    @property
    def title(self) -> str:
        """Return the display title for this placeholder view."""
        return self._title
