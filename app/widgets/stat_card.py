"""
Dashboard statistic card widget.

Reusable card component for displaying key financial metrics.
"""

from PySide2.QtWidgets import QFrame, QVBoxLayout, QLabel
from PySide2.QtCore import Qt

from app.utils.constants import Colors
from app.ui.theme import ThemeManager


class StatCard(QFrame):
    """
    A styled card widget displaying a financial statistic.

    Used on the dashboard to show metrics like balance, income, expenses, etc.
    """

    def __init__(
        self,
        title: str,
        value: str,
        subtitle: str = "",
        accent_color: str = Colors.PRIMARY,
        parent=None,
    ) -> None:
        super().__init__(parent)
        self.setObjectName("card")
        self.setStyleSheet(ThemeManager.card_style())
        self.setMinimumHeight(120)
        self._setup_ui(title, value, subtitle, accent_color)

    def _setup_ui(
        self, title: str, value: str, subtitle: str, accent_color: str
    ) -> None:
        """Build the card's internal layout."""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 16, 20, 16)
        layout.setSpacing(6)

        title_label = QLabel(title)
        title_label.setStyleSheet(f"""
            color: {Colors.TEXT_MUTED};
            font-size: 13px;
            font-weight: 500;
        """)
        layout.addWidget(title_label)

        value_label = QLabel(value)
        value_label.setStyleSheet(f"""
            color: {accent_color};
            font-size: 28px;
            font-weight: 700;
        """)
        layout.addWidget(value_label)

        if subtitle:
            subtitle_label = QLabel(subtitle)
            subtitle_label.setStyleSheet(f"""
                color: {Colors.TEXT_MUTED};
                font-size: 12px;
            """)
            layout.addWidget(subtitle_label)

        layout.addStretch()

    def update_value(self, value: str) -> None:
        """Update the displayed metric value (for future live data binding)."""
        value_labels = self.findChildren(QLabel)
        if len(value_labels) >= 2:
            value_labels[1].setText(value)
