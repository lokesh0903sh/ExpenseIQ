"""
Base dashboard card widget.

Provides shared styling and layout foundation for all dashboard cards.
"""

from PySide2.QtWidgets import QFrame, QVBoxLayout
from PySide2.QtCore import Qt

from app.utils.constants import Colors


class BaseCard(QFrame):
    """
    Reusable styled card container for dashboard components.

    Subclasses add their own content via the content_layout property.
    """

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setObjectName("dashboardCard")
        self._apply_base_style()
        self._outer_layout = QVBoxLayout(self)
        self._outer_layout.setContentsMargins(20, 18, 20, 18)
        self._outer_layout.setSpacing(12)
        self._content_layout = QVBoxLayout()
        self._content_layout.setSpacing(10)
        self._outer_layout.addLayout(self._content_layout)

    @property
    def content_layout(self) -> QVBoxLayout:
        """Return the inner content layout for subclasses."""
        return self._content_layout

    def _apply_base_style(self) -> None:
        """Apply the standard dark-theme card appearance."""
        self.setStyleSheet(f"""
            QFrame#dashboardCard {{
                background-color: {Colors.CARD};
                border: 1px solid {Colors.BORDER};
                border-radius: 14px;
            }}
            QFrame#dashboardCard:hover {{
                border-color: {Colors.PRIMARY};
            }}
        """)

    def set_minimum_card_height(self, height: int) -> None:
        """Set a minimum height for consistent card sizing."""
        self.setMinimumHeight(height)
