"""
Savings goal card widget with progress bar and completion status.

Displays goal name, amounts, deadline, and achievement state.
"""

from PySide2.QtWidgets import (
    QLabel, QHBoxLayout, QVBoxLayout, QProgressBar, QPushButton, QWidget,
)
from PySide2.QtCore import Qt, Signal

from app.services.goal_service import GoalData
from app.utils.constants import Colors
from app.widgets.base_card import BaseCard


class GoalCard(BaseCard):
    """
    Reusable savings goal card with progress tracking.

    Signals:
        edit_clicked: Emitted with GoalData when Edit is clicked.
        delete_clicked: Emitted with GoalData when Delete is clicked.
    """

    edit_clicked = Signal(object)
    delete_clicked = Signal(object)

    def __init__(self, goal: GoalData, parent=None) -> None:
        super().__init__(parent)
        self._goal = goal
        self._accent = Colors.SUCCESS if goal.is_completed else Colors.PRIMARY
        self._apply_border()
        self.set_minimum_card_height(210)
        self._setup_ui()

    def _apply_border(self) -> None:
        border = Colors.SUCCESS if self._goal.is_completed else Colors.BORDER
        self.setStyleSheet(f"""
            QFrame#dashboardCard {{
                background-color: {Colors.CARD};
                border: 2px solid {border};
                border-radius: 14px;
            }}
        """)

    def _setup_ui(self) -> None:
        layout = self.content_layout

        # Header
        header = QHBoxLayout()
        icon = "★" if self._goal.is_completed else "◎"
        icon_label = QLabel(icon)
        icon_label.setFixedSize(36, 36)
        icon_label.setAlignment(Qt.AlignCenter)
        icon_label.setStyleSheet(f"""
            background-color: {self._icon_bg()};
            border-radius: 10px;
            font-size: 18px;
            color: {self._accent};
        """)
        header.addWidget(icon_label)

        name_col = QVBoxLayout()
        name_col.setSpacing(2)
        name = QLabel(self._goal.name)
        name.setStyleSheet(f"""
            color: {Colors.TEXT}; font-size: 16px; font-weight: 700;
        """)
        name_col.addWidget(name)

        deadline = QLabel(f"Target: {self._goal.target_date_display}")
        deadline.setStyleSheet(f"color: {Colors.TEXT_MUTED}; font-size: 12px;")
        name_col.addWidget(deadline)
        header.addLayout(name_col, stretch=1)

        if self._goal.is_completed:
            badge = QLabel("Achieved!")
            badge.setStyleSheet(f"""
                color: {Colors.SUCCESS};
                background-color: rgba(34, 197, 94, 0.15);
                border-radius: 10px;
                padding: 3px 10px;
                font-size: 11px;
                font-weight: 700;
            """)
            header.addWidget(badge)
        layout.addLayout(header)

        # Amount stats
        amounts = QHBoxLayout()
        amounts.addWidget(self._stat("Saved", self._goal.current_display))
        amounts.addWidget(self._stat("Target", self._goal.target_display))
        amounts.addWidget(self._stat("Remaining", self._goal.remaining_display))
        layout.addLayout(amounts)

        # Completion percentage
        pct_row = QHBoxLayout()
        pct_label = QLabel(self._goal.completion_label)
        pct_label.setStyleSheet(f"""
            color: {self._accent}; font-size: 13px; font-weight: 700;
        """)
        pct_row.addWidget(pct_label)
        pct_row.addStretch()
        layout.addLayout(pct_row)

        # Progress bar
        self._progress_bar = QProgressBar()
        self._progress_bar.setRange(0, 100)
        self._progress_bar.setValue(int(self._goal.progress_percentage))
        self._progress_bar.setTextVisible(True)
        self._progress_bar.setFormat(f"{self._goal.progress_percentage:.0f}%")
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
        layout.addWidget(self._progress_bar)

        if self._goal.is_completed:
            achieved = QLabel("Goal completed — great job!")
            achieved.setStyleSheet(f"""
                color: {Colors.SUCCESS}; font-size: 12px; font-weight: 600;
            """)
            layout.addWidget(achieved)

        # Actions
        btn_row = QHBoxLayout()
        btn_row.addStretch()

        edit_btn = QPushButton("Edit")
        edit_btn.setCursor(Qt.PointingHandCursor)
        edit_btn.setStyleSheet(self._btn_style(Colors.PRIMARY))
        edit_btn.clicked.connect(lambda: self.edit_clicked.emit(self._goal))
        btn_row.addWidget(edit_btn)

        delete_btn = QPushButton("Delete")
        delete_btn.setCursor(Qt.PointingHandCursor)
        delete_btn.setStyleSheet(self._btn_style(Colors.DANGER))
        delete_btn.clicked.connect(lambda: self.delete_clicked.emit(self._goal))
        btn_row.addWidget(delete_btn)

        layout.addLayout(btn_row)

    def _stat(self, title: str, value: str) -> QWidget:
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

    def _icon_bg(self) -> str:
        if self._goal.is_completed:
            return "rgba(34, 197, 94, 0.15)"
        return "rgba(59, 130, 246, 0.15)"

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
