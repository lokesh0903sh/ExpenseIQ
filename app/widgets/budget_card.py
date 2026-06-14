"""
Budget card widget with progress bar and alert status.

Displays category budget, spending progress, and warning/danger alerts.
"""

from PySide2.QtWidgets import (
    QLabel, QHBoxLayout, QVBoxLayout, QProgressBar, QPushButton, QWidget,
)
from PySide2.QtCore import Qt, Signal

from app.services.budget_service import BudgetData
from app.utils.constants import Colors
from app.widgets.base_card import BaseCard


class BudgetCard(BaseCard):
    """
    Reusable budget card with progress tracking and action buttons.

    Signals:
        edit_clicked: Emitted with BudgetData when Edit is clicked.
        delete_clicked: Emitted with BudgetData when Delete is clicked.
    """

    edit_clicked = Signal(object)
    delete_clicked = Signal(object)

    STATUS_COLORS = {
        "ok": Colors.PRIMARY,
        "warning": Colors.WARNING,
        "danger": Colors.DANGER,
    }

    STATUS_BORDERS = {
        "ok": Colors.BORDER,
        "warning": Colors.WARNING,
        "danger": Colors.DANGER,
    }

    def __init__(self, budget: BudgetData, parent=None) -> None:
        super().__init__(parent)
        self._budget = budget
        self._accent = self.STATUS_COLORS.get(budget.status, Colors.PRIMARY)
        self._apply_status_border()
        self.set_minimum_card_height(200)
        self._setup_ui()

    def _apply_status_border(self) -> None:
        border_color = self.STATUS_BORDERS.get(self._budget.status, Colors.BORDER)
        self.setStyleSheet(f"""
            QFrame#dashboardCard {{
                background-color: {Colors.CARD};
                border: 2px solid {border_color};
                border-radius: 14px;
            }}
        """)

    def _setup_ui(self) -> None:
        layout = self.content_layout

        # Header: category name + status badge
        header = QHBoxLayout()
        name = QLabel(self._budget.category_name)
        name.setStyleSheet(f"""
            color: {Colors.TEXT};
            font-size: 16px;
            font-weight: 700;
        """)
        header.addWidget(name)
        header.addStretch()

        if self._budget.status != "ok":
            badge = QLabel(self._budget.status_label)
            badge.setStyleSheet(f"""
                color: {self._accent};
                background-color: {self._status_bg()};
                border-radius: 10px;
                padding: 3px 10px;
                font-size: 11px;
                font-weight: 600;
            """)
            header.addWidget(badge)
        layout.addLayout(header)

        # Amount row
        amounts = QHBoxLayout()
        amounts.addWidget(self._stat_label("Budget", self._budget.amount_display))
        amounts.addWidget(self._stat_label("Spent", self._budget.spent_display))
        amounts.addWidget(self._stat_label("Remaining", self._budget.remaining_display))
        layout.addLayout(amounts)

        # Progress bar
        progress_row = QHBoxLayout()
        self._progress_bar = QProgressBar()
        self._progress_bar.setRange(0, 100)
        self._progress_bar.setValue(min(int(self._budget.progress_percentage), 100))
        self._progress_bar.setTextVisible(True)
        self._progress_bar.setFormat(f"{self._budget.progress_percentage:.0f}%")
        self._progress_bar.setFixedHeight(22)
        self._progress_bar.setStyleSheet(f"""
            QProgressBar {{
                background-color: {Colors.BACKGROUND};
                border: none;
                border-radius: 11px;
                text-align: center;
                color: {Colors.TEXT};
                font-size: 11px;
                font-weight: 600;
            }}
            QProgressBar::chunk {{
                background-color: {self._accent};
                border-radius: 11px;
            }}
        """)
        progress_row.addWidget(self._progress_bar)
        layout.addLayout(progress_row)

        # Alert message
        if self._budget.status != "ok":
            alert = QLabel(self._alert_message())
            alert.setWordWrap(True)
            alert.setStyleSheet(f"""
                color: {self._accent};
                font-size: 12px;
                font-weight: 600;
                padding: 4px 0;
            """)
            layout.addWidget(alert)

        # Action buttons
        btn_row = QHBoxLayout()
        btn_row.addStretch()

        edit_btn = QPushButton("Edit")
        edit_btn.setCursor(Qt.PointingHandCursor)
        edit_btn.setStyleSheet(self._btn_style(Colors.PRIMARY))
        edit_btn.clicked.connect(lambda: self.edit_clicked.emit(self._budget))
        btn_row.addWidget(edit_btn)

        delete_btn = QPushButton("Delete")
        delete_btn.setCursor(Qt.PointingHandCursor)
        delete_btn.setStyleSheet(self._btn_style(Colors.DANGER))
        delete_btn.clicked.connect(lambda: self.delete_clicked.emit(self._budget))
        btn_row.addWidget(delete_btn)

        layout.addLayout(btn_row)

    def _stat_label(self, title: str, value: str) -> QWidget:
        widget = QWidget()
        col = QVBoxLayout(widget)
        col.setContentsMargins(0, 0, 0, 0)
        col.setSpacing(2)

        t = QLabel(title)
        t.setStyleSheet(f"color: {Colors.TEXT_MUTED}; font-size: 11px;")
        col.addWidget(t)

        v = QLabel(value)
        v.setStyleSheet(f"color: {Colors.TEXT}; font-size: 14px; font-weight: 700;")
        col.addWidget(v)
        return widget

    def _status_bg(self) -> str:
        if self._budget.status == "danger":
            return "rgba(239, 68, 68, 0.15)"
        return "rgba(245, 158, 11, 0.15)"

    def _alert_message(self) -> str:
        if self._budget.status == "danger":
            over = self._budget.spent - self._budget.amount
            from app.utils.formatters import format_currency
            return f"Over budget by {format_currency(over)}"
        return f"{self._budget.progress_percentage:.0f}% of budget used — limit approaching"

    @staticmethod
    def _btn_style(color: str) -> str:
        return f"""
            QPushButton {{
                background-color: transparent;
                border: 1px solid {color};
                border-radius: 6px;
                color: {color};
                font-size: 12px;
                font-weight: 600;
                padding: 4px 14px;
            }}
            QPushButton:hover {{
                background-color: {color};
                color: {Colors.TEXT};
            }}
        """

    def update_budget(self, budget: BudgetData) -> None:
        """Refresh card content with updated budget data."""
        # Rebuild is simpler than partial update for this card
        self._budget = budget
        while self.content_layout.count():
            item = self.content_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        self._accent = self.STATUS_COLORS.get(budget.status, Colors.PRIMARY)
        self._apply_status_border()
        self._setup_ui()
