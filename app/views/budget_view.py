"""
Budget management view.

Displays budget cards with progress bars, alerts, and CRUD actions.
"""

from datetime import datetime

from PySide2.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QSpinBox, QLabel,
    QScrollArea, QFrame, QGridLayout, QMessageBox,
)
from PySide2.QtCore import Qt, Signal

from app.services.budget_service import BudgetService, BudgetData
from app.services.category_service import CategoryService
from app.services.session_manager import AuthUser
from app.services.exceptions import BudgetNotFoundError
from app.views.budget_dialog import BudgetDialog
from app.widgets.budget_card import BudgetCard
from app.widgets.message_banner import MessageBanner
from app.widgets.section_header import SectionHeader
from app.utils.constants import Colors


class BudgetView(QWidget):
    """
    Budget management screen with progress cards and alert messages.

    Signals:
        data_changed: Emitted after budget CRUD (optional hook for other views).
    """

    data_changed = Signal()

    def __init__(
        self,
        user: AuthUser,
        budget_service: BudgetService | None = None,
        category_service: CategoryService | None = None,
        parent=None,
    ) -> None:
        super().__init__(parent)
        self._user = user
        self._service = budget_service or BudgetService()
        self._category_service = category_service or CategoryService()
        self._budgets: list[BudgetData] = []
        self._cards: list[BudgetCard] = []
        self._setup_ui()
        self.refresh()

    def _setup_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(32, 24, 32, 32)
        layout.setSpacing(16)

        layout.addWidget(SectionHeader(
            "Budget Management",
            "Set monthly spending limits and track your progress",
        ))

        self._banner = MessageBanner()
        layout.addWidget(self._banner)

        self._alert_banner = MessageBanner()
        layout.addWidget(self._alert_banner)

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

        toolbar.addWidget(self._filter_label("Month:"))
        self._month_spin = QSpinBox()
        self._month_spin.setRange(1, 12)
        self._month_spin.setValue(datetime.now().month)
        self._month_spin.setFixedHeight(40)
        self._month_spin.setStyleSheet(self._spin_style())
        self._month_spin.valueChanged.connect(self.refresh)
        toolbar.addWidget(self._month_spin)

        toolbar.addWidget(self._filter_label("Year:"))
        self._year_spin = QSpinBox()
        self._year_spin.setRange(2000, 2100)
        self._year_spin.setValue(datetime.now().year)
        self._year_spin.setFixedHeight(40)
        self._year_spin.setStyleSheet(self._spin_style())
        self._year_spin.valueChanged.connect(self.refresh)
        toolbar.addWidget(self._year_spin)

        toolbar.addStretch()

        add_btn = QPushButton("+ Create Budget")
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
        """Reload budgets and rebuild progress cards."""
        month = self._month_spin.value() if hasattr(self, "_month_spin") else datetime.now().month
        year = self._year_spin.value() if hasattr(self, "_year_spin") else datetime.now().year

        self._budgets = self._service.list_with_progress(self._user.id, month, year)
        self._rebuild_cards()
        self._update_alerts()

    def _rebuild_cards(self) -> None:
        """Clear and rebuild the budget card grid."""
        while self._cards_layout.count():
            item = self._cards_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        self._cards.clear()

        if not self._budgets:
            empty = QLabel("No budgets set for this period.\nClick '+ Create Budget' to add one.")
            empty.setAlignment(Qt.AlignCenter)
            empty.setStyleSheet(f"""
                color: {Colors.TEXT_MUTED};
                font-size: 14px;
                padding: 48px;
            """)
            self._cards_layout.addWidget(empty, 0, 0, 1, 2)
            return

        for index, budget in enumerate(self._budgets):
            card = BudgetCard(budget)
            card.edit_clicked.connect(self._on_edit_clicked)
            card.delete_clicked.connect(self._on_delete_clicked)
            row, col = divmod(index, 2)
            self._cards_layout.addWidget(card, row, col)
            self._cards.append(card)

    def _update_alerts(self) -> None:
        """Show warning/danger alert banner for budgets nearing or exceeding limits."""
        alerts = self._service.get_alerts(self._budgets)
        if alerts:
            variant = "error" if any(b.status == "danger" for b in self._budgets) else "info"
            if variant == "info":
                self._alert_banner.show_info("\n".join(alerts))
            else:
                self._alert_banner.show_error("\n".join(alerts))
        else:
            self._alert_banner.hide_message()

    def _on_add_clicked(self) -> None:
        dialog = BudgetDialog(
            self._service,
            self._category_service,
            self._user.id,
            default_month=self._month_spin.value(),
            default_year=self._year_spin.value(),
            parent=self,
        )
        if dialog.exec_() == BudgetDialog.Accepted:
            self._banner.show_success(
                f"Budget for '{dialog.result_data.category_name}' created."
            )
            self.refresh()
            self.data_changed.emit()

    def _on_edit_clicked(self, budget: BudgetData) -> None:
        dialog = BudgetDialog(
            self._service,
            self._category_service,
            self._user.id,
            budget=budget,
            parent=self,
        )
        if dialog.exec_() == BudgetDialog.Accepted:
            self._banner.show_success(
                f"Budget for '{dialog.result_data.category_name}' updated."
            )
            self.refresh()
            self.data_changed.emit()

    def _on_delete_clicked(self, budget: BudgetData) -> None:
        reply = QMessageBox.question(
            self,
            "Delete Budget",
            f"Delete budget for '{budget.category_name}' "
            f"({budget.period_label})?\n\nThis cannot be undone.",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
        )
        if reply != QMessageBox.Yes:
            return

        try:
            message = self._service.delete(budget.id)
            self._banner.show_success(message)
            self.refresh()
            self.data_changed.emit()
        except BudgetNotFoundError as exc:
            self._banner.show_error(exc.message)
            self.refresh()

    @staticmethod
    def _filter_label(text: str) -> QLabel:
        label = QLabel(text)
        label.setStyleSheet(f"color: {Colors.TEXT_MUTED}; font-weight: 600;")
        return label

    @staticmethod
    def _spin_style() -> str:
        return f"""
            QSpinBox {{
                background-color: {Colors.CARD};
                border: 1px solid {Colors.BORDER};
                border-radius: 8px;
                padding: 8px 14px;
                color: {Colors.TEXT};
                min-width: 80px;
            }}
            QSpinBox:focus {{ border-color: {Colors.PRIMARY}; }}
        """
