"""
Savings goals management view.

Displays goal cards with progress bars and achievement notifications.
"""

from PySide2.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLineEdit, QLabel,
    QScrollArea, QFrame, QGridLayout, QMessageBox,
)
from PySide2.QtCore import Qt, Signal

from app.services.goal_service import GoalService, GoalData
from app.services.exceptions import GoalNotFoundError
from app.views.goal_dialog import GoalDialog
from app.widgets.goal_card import GoalCard
from app.widgets.message_banner import MessageBanner
from app.widgets.section_header import SectionHeader
from app.utils.constants import Colors


class GoalView(QWidget):
    """
    Savings goals screen with progress cards and achievement alerts.

    Signals:
        data_changed: Emitted after goal CRUD operations.
    """

    data_changed = Signal()

    def __init__(
        self,
        goal_service: GoalService | None = None,
        parent=None,
    ) -> None:
        super().__init__(parent)
        self._service = goal_service or GoalService()
        self._goals: list[GoalData] = []
        self._setup_ui()
        self.refresh()

    def _setup_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(32, 24, 32, 32)
        layout.setSpacing(16)

        layout.addWidget(SectionHeader(
            "Savings Goals",
            "Set targets and track your progress toward financial milestones",
        ))

        self._banner = MessageBanner()
        layout.addWidget(self._banner)

        self._achievement_banner = MessageBanner()
        layout.addWidget(self._achievement_banner)

        layout.addLayout(self._create_toolbar())

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setStyleSheet("QScrollArea { border: none; background: transparent; }")

        self._cards_container = QWidget()
        self._cards_layout = QGridLayout(self._cards_container)
        self._cards_layout.setSpacing(16)
        self._cards_layout.setContentsMargins(0, 0, 0, 0)

        scroll.setWidget(self._cards_container)
        layout.addWidget(scroll, stretch=1)

    def _create_toolbar(self) -> QHBoxLayout:
        toolbar = QHBoxLayout()
        toolbar.setSpacing(12)

        self._search_input = QLineEdit()
        self._search_input.setPlaceholderText("Search goals...")
        self._search_input.setFixedHeight(40)
        self._search_input.setStyleSheet(f"""
            QLineEdit {{
                background-color: {Colors.CARD};
                border: 1px solid {Colors.BORDER};
                border-radius: 8px;
                padding: 8px 14px;
                color: {Colors.TEXT};
            }}
            QLineEdit:focus {{ border-color: {Colors.PRIMARY}; }}
        """)
        self._search_input.textChanged.connect(self.refresh)
        toolbar.addWidget(self._search_input, stretch=1)

        add_btn = QPushButton("+ Create Goal")
        add_btn.setObjectName("primaryButton")
        add_btn.setCursor(Qt.PointingHandCursor)
        add_btn.setFixedHeight(40)
        add_btn.setStyleSheet(f"""
            QPushButton#primaryButton {{
                background-color: {Colors.PRIMARY};
                border: none;
                border-radius: 8px;
                color: {Colors.TEXT};
                font-weight: 600;
                padding: 0 20px;
            }}
            QPushButton#primaryButton:hover {{
                background-color: {Colors.SIDEBAR_ACTIVE};
            }}
        """)
        add_btn.clicked.connect(self._on_add_clicked)
        toolbar.addWidget(add_btn)

        return toolbar

    def refresh(self) -> None:
        """Reload goals and rebuild the card grid."""
        query = self._search_input.text() if hasattr(self, "_search_input") else ""
        self._goals = self._service.get_all(query)
        self._rebuild_cards()
        self._update_achievement_banner()

    def _rebuild_cards(self) -> None:
        while self._cards_layout.count():
            item = self._cards_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        if not self._goals:
            empty = QLabel(
                "No savings goals yet.\nClick '+ Create Goal' to set your first target."
            )
            empty.setAlignment(Qt.AlignCenter)
            empty.setStyleSheet(f"""
                color: {Colors.TEXT_MUTED};
                font-size: 14px;
                padding: 48px;
            """)
            self._cards_layout.addWidget(empty, 0, 0, 1, 2)
            return

        for index, goal in enumerate(self._goals):
            card = GoalCard(goal)
            card.edit_clicked.connect(self._on_edit_clicked)
            card.delete_clicked.connect(self._on_delete_clicked)
            row, col = divmod(index, 2)
            self._cards_layout.addWidget(card, row, col)

    def _update_achievement_banner(self) -> None:
        """Show banner for completed goals."""
        completed = self._service.get_completed_goals(self._goals)
        if completed:
            names = ", ".join(g.name for g in completed)
            self._achievement_banner.show_success(
                f"★ Goals achieved: {names}"
            )
        else:
            self._achievement_banner.hide_message()

    def _on_add_clicked(self) -> None:
        dialog = GoalDialog(self._service, parent=self)
        if dialog.exec_() == GoalDialog.Accepted and dialog.result:
            self._banner.show_success(
                f"Goal '{dialog.result.goal.name}' created successfully."
            )
            self._handle_save_result(dialog.result)
            self.refresh()
            self.data_changed.emit()

    def _on_edit_clicked(self, goal: GoalData) -> None:
        dialog = GoalDialog(self._service, goal=goal, parent=self)
        if dialog.exec_() == GoalDialog.Accepted and dialog.result:
            self._banner.show_success(
                f"Goal '{dialog.result.goal.name}' updated successfully."
            )
            self._handle_save_result(dialog.result)
            self.refresh()
            self.data_changed.emit()

    def _handle_save_result(self, result) -> None:
        """Show achievement notification when a goal reaches 100%."""
        if result.achievement_message:
            self._achievement_banner.show_success(result.achievement_message)
            QMessageBox.information(
                self,
                "Goal Achieved!",
                f"🎉 {result.achievement_message}",
                QMessageBox.Ok,
            )

    def _on_delete_clicked(self, goal: GoalData) -> None:
        reply = QMessageBox.question(
            self,
            "Delete Goal",
            f"Delete savings goal '{goal.name}'?\n\nThis cannot be undone.",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
        )
        if reply != QMessageBox.Yes:
            return

        try:
            message = self._service.delete(goal.id)
            self._banner.show_success(message)
            self.refresh()
            self.data_changed.emit()
        except GoalNotFoundError as exc:
            self._banner.show_error(exc.message)
            self.refresh()
