"""
Reusable smart insight card widget.

Displays an automatic financial insight with value, detail, and trend.
"""

from PySide2.QtWidgets import QLabel, QHBoxLayout, QVBoxLayout
from PySide2.QtCore import Qt

from app.services.insights_service import InsightData
from app.utils.constants import Colors
from app.widgets.base_card import BaseCard


class InsightCard(BaseCard):
    """
    Reusable dashboard card for smart insights.

    Shows icon, title, primary value, detail text, and optional trend badge.
    """

    TREND_ICONS = {
        "up": "▲",
        "down": "▼",
        "neutral": "●",
    }

    TREND_COLORS = {
        "up": Colors.DANGER,
        "down": Colors.SUCCESS,
        "neutral": Colors.TEXT_MUTED,
    }

    def __init__(self, insight: InsightData | None = None, parent=None) -> None:
        super().__init__(parent)
        self.set_minimum_card_height(140)
        self._value_label: QLabel
        self._detail_label: QLabel
        self._trend_label: QLabel | None = None
        self._title_label: QLabel
        self._icon_label: QLabel
        self._accent_color = Colors.PRIMARY
        self._setup_ui()
        if insight:
            self.update_insight(insight)

    def _setup_ui(self) -> None:
        layout = self.content_layout

        header = QHBoxLayout()
        header.setSpacing(10)

        self._icon_label = QLabel("💡")
        self._icon_label.setFixedSize(40, 40)
        self._icon_label.setAlignment(Qt.AlignCenter)
        header.addWidget(self._icon_label)

        self._title_label = QLabel("Insight")
        self._title_label.setStyleSheet(f"""
            color: {Colors.TEXT_MUTED};
            font-size: 12px;
            font-weight: 700;
        """)
        header.addWidget(self._title_label, stretch=1)

        self._trend_label = QLabel()
        self._trend_label.setStyleSheet(f"""
            color: {Colors.TEXT_MUTED};
            font-size: 11px;
            font-weight: 600;
        """)
        header.addWidget(self._trend_label)
        layout.addLayout(header)

        self._value_label = QLabel("—")
        self._value_label.setStyleSheet(f"""
            color: {Colors.PRIMARY};
            font-size: 24px;
            font-weight: 800;
        """)
        layout.addWidget(self._value_label)

        self._detail_label = QLabel("")
        self._detail_label.setWordWrap(True)
        self._detail_label.setStyleSheet(f"""
            color: {Colors.TEXT_MUTED};
            font-size: 12px;
        """)
        layout.addWidget(self._detail_label)

    def update_insight(self, insight: InsightData) -> None:
        """Refresh the card with new insight data."""
        self._accent_color = insight.accent_color
        self._icon_label.setText(insight.icon)
        self._icon_label.setStyleSheet(f"""
            background-color: {self._muted_accent(insight.accent_color)};
            border-radius: 10px;
            font-size: 18px;
        """)
        self._title_label.setText(insight.title)
        self._value_label.setText(insight.value)
        self._value_label.setStyleSheet(f"""
            color: {insight.accent_color};
            font-size: 24px;
            font-weight: 800;
        """)
        self._detail_label.setText(insight.detail)

        if insight.trend_label and self._trend_label:
            icon = self.TREND_ICONS.get(insight.trend, "●")
            color = self.TREND_COLORS.get(insight.trend, Colors.TEXT_MUTED)
            if insight.key == "spending_growth" and insight.trend == "down":
                color = Colors.SUCCESS
            elif insight.key == "spending_growth" and insight.trend == "up":
                color = Colors.DANGER
            elif insight.key == "budget_utilization" and insight.trend == "down":
                color = Colors.SUCCESS
            self._trend_label.setText(f"{icon} {insight.trend_label}")
            self._trend_label.setStyleSheet(f"""
                color: {color};
                font-size: 11px;
                font-weight: 600;
            """)
            self._trend_label.setVisible(True)
        elif self._trend_label:
            self._trend_label.setVisible(False)

    @staticmethod
    def _muted_accent(color: str) -> str:
        color_map = {
            Colors.PRIMARY: "rgba(59, 130, 246, 0.15)",
            Colors.SUCCESS: "rgba(34, 197, 94, 0.15)",
            Colors.DANGER: "rgba(239, 68, 68, 0.15)",
            Colors.WARNING: "rgba(245, 158, 11, 0.15)",
        }
        return color_map.get(color, "rgba(59, 130, 246, 0.15)")
