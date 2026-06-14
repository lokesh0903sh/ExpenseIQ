"""
Section header widget for dashboard content groups.
"""

from PySide2.QtWidgets import QWidget, QVBoxLayout, QLabel, QHBoxLayout
from PySide2.QtCore import Qt

from app.utils.constants import Colors


class SectionHeader(QWidget):
    """Reusable section title with optional subtitle for dashboard groups."""

    def __init__(
        self,
        title: str,
        subtitle: str = "",
        parent=None,
    ) -> None:
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 8, 0, 4)
        layout.setSpacing(4)

        row = QHBoxLayout()
        title_label = QLabel(title)
        title_label.setStyleSheet(f"""
            color: {Colors.TEXT};
            font-size: 18px;
            font-weight: 700;
        """)
        row.addWidget(title_label)
        row.addStretch()
        layout.addLayout(row)

        if subtitle:
            sub = QLabel(subtitle)
            sub.setStyleSheet(f"color: {Colors.TEXT_MUTED}; font-size: 13px;")
            layout.addWidget(sub)
