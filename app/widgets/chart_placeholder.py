"""
Chart placeholder card for dashboard analytics sections.

Displays a titled card with an icon and coming-soon message
until real charts are implemented in a later phase.
"""

from PySide2.QtWidgets import QLabel, QVBoxLayout, QHBoxLayout
from PySide2.QtCore import Qt

from app.utils.constants import Colors
from app.widgets.base_card import BaseCard


class ChartPlaceholderCard(BaseCard):
    """
    Placeholder card for future chart widgets (pie, bar, line).

    Provides consistent sizing and visual structure across the dashboard.
    """

    def __init__(
        self,
        title: str,
        description: str,
        icon: str,
        chart_type: str = "chart",
        parent=None,
    ) -> None:
        super().__init__(parent)
        self._chart_type = chart_type
        self.set_minimum_card_height(260)
        self._setup_ui(title, description, icon)

    def _setup_ui(self, title: str, description: str, icon: str) -> None:
        layout = self.content_layout

        # Title row
        title_row = QHBoxLayout()
        title_label = QLabel(title)
        title_label.setStyleSheet(f"""
            color: {Colors.TEXT};
            font-size: 16px;
            font-weight: 700;
        """)
        title_row.addWidget(title_label)
        title_row.addStretch()

        badge = QLabel("Coming Soon")
        badge.setStyleSheet(f"""
            color: {Colors.PRIMARY};
            background-color: rgba(59, 130, 246, 0.12);
            border-radius: 10px;
            padding: 3px 10px;
            font-size: 11px;
            font-weight: 600;
        """)
        title_row.addWidget(badge)
        layout.addLayout(title_row)

        # Chart preview area
        preview = QLabel()
        preview.setAlignment(Qt.AlignCenter)
        preview.setMinimumHeight(140)
        preview.setStyleSheet(f"""
            background-color: {Colors.BACKGROUND};
            border: 1px dashed {Colors.BORDER};
            border-radius: 10px;
        """)
        preview.setText(self._build_preview_text(icon))
        layout.addWidget(preview)

        # Description
        desc_label = QLabel(description)
        desc_label.setWordWrap(True)
        desc_label.setAlignment(Qt.AlignCenter)
        desc_label.setStyleSheet(f"""
            color: {Colors.TEXT_MUTED};
            font-size: 12px;
        """)
        layout.addWidget(desc_label)

    def _build_preview_text(self, icon: str) -> str:
        """Build placeholder preview content based on chart type."""
        type_labels = {
            "pie": "Pie Chart Preview",
            "bar": "Bar Chart Preview",
            "line": "Line Chart Preview",
        }
        label = type_labels.get(self._chart_type, "Chart Preview")
        return f"{icon}\n\n{label}"
