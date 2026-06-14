"""
Budget add/edit dialog.

Modal popup for creating and updating monthly category budgets.
"""

from datetime import datetime
from typing import Optional

from PySide2.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QPushButton, QLabel, QComboBox, QSpinBox,
)
from PySide2.QtCore import Qt

from app.models.category import CategoryType
from app.services.budget_service import BudgetService, BudgetData
from app.services.category_service import CategoryService
from app.services.exceptions import (
    ValidationError,
    BudgetNotFoundError,
    DuplicateBudgetError,
    CategoryNotFoundError,
)
from app.widgets.form_input import FormInput
from app.widgets.message_banner import MessageBanner
from app.utils.constants import Colors


class BudgetDialog(QDialog):
    """
    Modal dialog for adding or editing a budget.

    Args:
        budget_service: BudgetService instance.
        category_service: CategoryService for expense category list.
        user_id: Authenticated user ID (for progress preview).
        budget: Existing BudgetData for edit mode; None for add.
        parent: Parent widget.
    """

    def __init__(
        self,
        budget_service: BudgetService,
        category_service: CategoryService,
        user_id: int,
        budget: Optional[BudgetData] = None,
        *,
        default_month: Optional[int] = None,
        default_year: Optional[int] = None,
        parent=None,
    ) -> None:
        super().__init__(parent)
        self._service = budget_service
        self._category_service = category_service
        self._user_id = user_id
        self._budget = budget
        self._is_edit = budget is not None
        self._result_data: Optional[BudgetData] = None

        now = datetime.now()
        self._default_month = default_month or now.month
        self._default_year = default_year or now.year

        title = "Edit Budget" if self._is_edit else "Create Budget"
        self.setWindowTitle(title)
        self.setModal(True)
        self.setMinimumWidth(420)
        self._setup_ui(title)
        self._apply_styles()
        self._load_categories()

        if self._is_edit and budget:
            self._populate_form(budget)
        else:
            self._month_spin.setValue(self._default_month)
            self._year_spin.setValue(self._default_year)

    @property
    def result_data(self) -> Optional[BudgetData]:
        return self._result_data

    def _setup_ui(self, title: str) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(14)

        heading = QLabel(title)
        heading.setStyleSheet(f"""
            font-size: 20px; font-weight: 700; color: {Colors.TEXT};
        """)
        layout.addWidget(heading)

        self._banner = MessageBanner()
        layout.addWidget(self._banner)

        layout.addWidget(self._label("Category"))
        self._category_combo = QComboBox()
        self._category_combo.setStyleSheet(self._combo_style())
        layout.addWidget(self._category_combo)

        self._amount_input = FormInput("Budget Amount", "e.g. 5000")
        layout.addWidget(self._amount_input)

        period_row = QHBoxLayout()
        period_row.setSpacing(12)

        month_col = QVBoxLayout()
        month_col.addWidget(self._label("Month"))
        self._month_spin = QSpinBox()
        self._month_spin.setRange(1, 12)
        self._month_spin.setStyleSheet(self._combo_style())
        month_col.addWidget(self._month_spin)
        period_row.addLayout(month_col)

        year_col = QVBoxLayout()
        year_col.addWidget(self._label("Year"))
        self._year_spin = QSpinBox()
        self._year_spin.setRange(2000, 2100)
        self._year_spin.setStyleSheet(self._combo_style())
        year_col.addWidget(self._year_spin)
        period_row.addLayout(year_col)

        layout.addLayout(period_row)

        btn_row = QHBoxLayout()
        btn_row.addStretch()

        cancel_btn = QPushButton("Cancel")
        cancel_btn.setFixedHeight(40)
        cancel_btn.clicked.connect(self.reject)
        btn_row.addWidget(cancel_btn)

        save_label = "Save Changes" if self._is_edit else "Create Budget"
        self._save_btn = QPushButton(save_label)
        self._save_btn.setObjectName("primaryButton")
        self._save_btn.setFixedHeight(40)
        self._save_btn.clicked.connect(self._on_save)
        btn_row.addWidget(self._save_btn)

        layout.addLayout(btn_row)

    def _populate_form(self, budget: BudgetData) -> None:
        self._amount_input.set_text(str(budget.amount))
        self._month_spin.setValue(budget.month)
        self._year_spin.setValue(budget.year)
        for i in range(self._category_combo.count()):
            if self._category_combo.itemData(i) == budget.category_id:
                self._category_combo.setCurrentIndex(i)
                break

    def _load_categories(self) -> None:
        self._category_combo.clear()
        categories = self._category_service.search(category_type=CategoryType.EXPENSE)
        for cat in categories:
            self._category_combo.addItem(cat.name, cat.id)
        if self._category_combo.count() == 0:
            self._category_combo.addItem("No expense categories", None)

    def _on_save(self) -> None:
        self._banner.hide_message()
        self._amount_input.clear_error()

        category_id = self._category_combo.currentData()
        amount = self._amount_input.text()
        month = self._month_spin.value()
        year = self._year_spin.value()

        try:
            if category_id is None:
                raise ValidationError(
                    "Please create an expense category first.",
                    {"category": "No expense category available."},
                )

            if self._is_edit and self._budget:
                self._result_data = self._service.update(
                    self._user_id,
                    self._budget.id,
                    category_id,
                    amount,
                    month,
                    year,
                )
            else:
                self._result_data = self._service.create(
                    self._user_id,
                    category_id,
                    amount,
                    month,
                    year,
                )
            self.accept()
        except ValidationError as exc:
            for field, error in exc.field_errors.items():
                if field == "amount":
                    self._amount_input.set_error(error)
            self._banner.show_error(exc.message)
        except (DuplicateBudgetError, BudgetNotFoundError, CategoryNotFoundError) as exc:
            self._banner.show_error(exc.message)

    @staticmethod
    def _label(text: str) -> QLabel:
        label = QLabel(text)
        label.setStyleSheet(f"""
            color: {Colors.TEXT}; font-size: 13px; font-weight: 600;
        """)
        return label

    @staticmethod
    def _combo_style() -> str:
        return f"""
            QComboBox, QSpinBox {{
                background-color: {Colors.BACKGROUND};
                border: 1px solid {Colors.BORDER};
                border-radius: 8px;
                padding: 10px 14px;
                color: {Colors.TEXT};
            }}
            QComboBox:focus, QSpinBox:focus {{ border-color: {Colors.PRIMARY}; }}
            QComboBox QAbstractItemView {{
                background-color: {Colors.CARD};
                color: {Colors.TEXT};
                selection-background-color: {Colors.PRIMARY};
            }}
        """

    def _apply_styles(self) -> None:
        self.setStyleSheet(f"""
            QDialog {{ background-color: {Colors.CARD}; }}
            QPushButton {{
                background-color: {Colors.BACKGROUND};
                border: 1px solid {Colors.BORDER};
                border-radius: 8px;
                padding: 8px 20px;
                color: {Colors.TEXT};
            }}
            QPushButton#primaryButton {{
                background-color: {Colors.PRIMARY};
                border: none;
                font-weight: 600;
            }}
            QPushButton#primaryButton:hover {{
                background-color: {Colors.SIDEBAR_ACTIVE};
            }}
        """)
