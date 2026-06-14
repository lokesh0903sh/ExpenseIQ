"""
Metric card widget for dashboard financial summaries.

Displays an icon, title, primary value, and optional subtitle/trend.
"""

from PySide2.QtWidgets import QLabel, QHBoxLayout, QWidget, QVBoxLayout
from PySide2.QtCore import Qt

from app.utils.constants import Colors
from app.widgets.base_card import BaseCard


class MetricCard(BaseCard):
    """
    Reusable dashboard metric card with icon and accent styling.

    Used for Total Balance, Monthly Income, Monthly Expense, and Savings.
    """

    def __init__(
        self,
        title: str,
        value: str,
        icon: str,
        *,
        subtitle: str = "",
        accent_color: str = Colors.PRIMARY,
        icon_bg: str | None = None,
        parent=None,
    ) -> None:
        super().__init__(parent)
        self._accent_color = accent_color
        self._icon_bg = icon_bg or self._muted_accent(accent_color)
        self.set_minimum_card_height(130)
        self._value_label: QLabel
        self._subtitle_label: QLabel | None = None
        self._setup_ui(title, value, icon, subtitle)

    def _setup_ui(self, title: str, value: str, icon: str, subtitle: str) -> None:
        layout = self.content_layout

        # Header row: icon + title
        header = QHBoxLayout()
        header.setSpacing(12)

        icon_container = QLabel(icon)
        icon_container.setFixedSize(42, 42)
        icon_container.setAlignment(Qt.AlignCenter)
        icon_container.setStyleSheet(f"""
            background-color: {self._icon_bg};
            border-radius: 10px;
            font-size: 20px;
        """)
        header.addWidget(icon_container)

        title_label = QLabel(title)
        title_label.setStyleSheet(f"""
            color: {Colors.TEXT_MUTED};
            font-size: 13px;
            font-weight: 600;
        """)
        header.addWidget(title_label, stretch=1)
        header.addStretch()
        layout.addLayout(header)

        # Primary value
        self._value_label = QLabel(value)
        self._value_label.setStyleSheet(f"""
            color: {self._accent_color};
            font-size: 30px;
            font-weight: 800;
            padding-left: 2px;
        """)
        layout.addWidget(self._value_label)

        # Subtitle
        if subtitle:
            self._subtitle_label = QLabel(subtitle)
            self._subtitle_label.setStyleSheet(f"""
                color: {Colors.TEXT_MUTED};
                font-size: 12px;
            """)
            layout.addWidget(self._subtitle_label)

    def update_metric(self, value: str, subtitle: str = "") -> None:
        """Update the displayed value and optional subtitle."""
        self._value_label.setText(value)
        if self._subtitle_label is not None and subtitle:
            self._subtitle_label.setText(subtitle)

    @staticmethod
    def _muted_accent(color: str) -> str:
        """Return a semi-transparent background tint for the icon container."""
        color_map = {
            Colors.PRIMARY: "rgba(59, 130, 246, 0.15)",
            Colors.SUCCESS: "rgba(34, 197, 94, 0.15)",
            Colors.DANGER: "rgba(239, 68, 68, 0.15)",
            Colors.WARNING: "rgba(245, 158, 11, 0.15)",
        }
        return color_map.get(color, "rgba(59, 130, 246, 0.15)")
