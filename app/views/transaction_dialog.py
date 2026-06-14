"""
Transaction add/edit dialog.

Modal popup for creating and updating transactions.
"""

from datetime import date
from typing import Optional

from PySide2.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QPushButton, QLabel, QComboBox,
    QDateEdit, QTextEdit,
)
from PySide2.QtCore import Qt, QDate

from app.models.category import CategoryType
from app.models.transaction import TransactionType
from app.services.transaction_service import TransactionService, TransactionData
from app.services.category_service import CategoryService
from app.services.exceptions import (
    ValidationError,
    TransactionNotFoundError,
    CategoryNotFoundError,
)
from app.widgets.form_input import FormInput
from app.widgets.message_banner import MessageBanner
from app.utils.constants import Colors


class TransactionDialog(QDialog):
    """
    Modal dialog for adding or editing a transaction.

    Args:
        transaction_service: TransactionService instance.
        category_service: CategoryService for populating category list.
        user_id: Authenticated user ID.
        transaction: Existing TransactionData for edit mode; None for add.
        parent: Parent widget.
    """

    def __init__(
        self,
        transaction_service: TransactionService,
        category_service: CategoryService,
        user_id: int,
        transaction: Optional[TransactionData] = None,
        parent=None,
    ) -> None:
        super().__init__(parent)
        self._service = transaction_service
        self._category_service = category_service
        self._user_id = user_id
        self._transaction = transaction
        self._is_edit = transaction is not None
        self._result_data: Optional[TransactionData] = None

        title = "Edit Transaction" if self._is_edit else "Add Transaction"
        self.setWindowTitle(title)
        self.setModal(True)
        self.setMinimumWidth(440)
        self._setup_ui(title)
        self._apply_styles()
        self._load_categories()

        if self._is_edit and transaction:
            self._populate_form(transaction)

    @property
    def result_data(self) -> Optional[TransactionData]:
        """Return the created/updated transaction after successful save."""
        return self._result_data

    def _setup_ui(self, title: str) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(14)

        heading = QLabel(title)
        heading.setStyleSheet(f"""
            font-size: 20px;
            font-weight: 700;
            color: {Colors.TEXT};
        """)
        layout.addWidget(heading)

        self._banner = MessageBanner()
        layout.addWidget(self._banner)

        # Type
        layout.addWidget(self._label("Type"))
        self._type_combo = QComboBox()
        self._type_combo.addItem("Income", TransactionType.INCOME)
        self._type_combo.addItem("Expense", TransactionType.EXPENSE)
        self._type_combo.setStyleSheet(self._combo_style())
        self._type_combo.currentIndexChanged.connect(self._load_categories)
        layout.addWidget(self._type_combo)

        self._amount_input = FormInput("Amount", "e.g. 1500.00")
        layout.addWidget(self._amount_input)

        # Category
        layout.addWidget(self._label("Category"))
        self._category_combo = QComboBox()
        self._category_combo.setStyleSheet(self._combo_style())
        layout.addWidget(self._category_combo)

        # Date
        layout.addWidget(self._label("Date"))
        self._date_edit = QDateEdit()
        self._date_edit.setCalendarPopup(True)
        self._date_edit.setDate(QDate.currentDate())
        self._date_edit.setDisplayFormat("dd MMM yyyy")
        self._date_edit.setStyleSheet(self._combo_style())
        layout.addWidget(self._date_edit)

        # Description
        layout.addWidget(self._label("Description"))
        self._description_input = QTextEdit()
        self._description_input.setPlaceholderText("Optional description...")
        self._description_input.setMaximumHeight(80)
        self._description_input.setStyleSheet(f"""
            QTextEdit {{
                background-color: {Colors.BACKGROUND};
                border: 1px solid {Colors.BORDER};
                border-radius: 8px;
                padding: 10px 14px;
                color: {Colors.TEXT};
                font-size: 14px;
            }}
            QTextEdit:focus {{
                border-color: {Colors.PRIMARY};
            }}
        """)
        layout.addWidget(self._description_input)

        # Buttons
        btn_row = QHBoxLayout()
        btn_row.addStretch()

        cancel_btn = QPushButton("Cancel")
        cancel_btn.setCursor(Qt.PointingHandCursor)
        cancel_btn.setFixedHeight(40)
        cancel_btn.clicked.connect(self.reject)
        btn_row.addWidget(cancel_btn)

        save_label = "Save Changes" if self._is_edit else "Add Transaction"
        self._save_btn = QPushButton(save_label)
        self._save_btn.setObjectName("primaryButton")
        self._save_btn.setCursor(Qt.PointingHandCursor)
        self._save_btn.setFixedHeight(40)
        self._save_btn.clicked.connect(self._on_save)
        btn_row.addWidget(self._save_btn)

        layout.addLayout(btn_row)

    def _populate_form(self, transaction: TransactionData) -> None:
        """Fill form fields from existing transaction data."""
        type_index = (
            0 if transaction.transaction_type == TransactionType.INCOME else 1
        )
        self._type_combo.setCurrentIndex(type_index)
        self._load_categories()

        self._amount_input.set_text(str(transaction.amount))
        self._description_input.setPlainText(transaction.description)

        qdate = QDate(
            transaction.transaction_date.year,
            transaction.transaction_date.month,
            transaction.transaction_date.day,
        )
        self._date_edit.setDate(qdate)

        for i in range(self._category_combo.count()):
            if self._category_combo.itemData(i) == transaction.category_id:
                self._category_combo.setCurrentIndex(i)
                break

    def _load_categories(self) -> None:
        """Reload category dropdown filtered by selected transaction type."""
        tx_type = self._type_combo.currentData()
        cat_type = (
            CategoryType.INCOME
            if tx_type == TransactionType.INCOME
            else CategoryType.EXPENSE
        )

        self._category_combo.clear()
        categories = self._category_service.search(category_type=cat_type)
        for cat in categories:
            self._category_combo.addItem(cat.name, cat.id)

        if self._category_combo.count() == 0:
            self._category_combo.addItem("No categories available", None)

    def _on_save(self) -> None:
        """Validate and save the transaction."""
        self._banner.hide_message()
        self._amount_input.clear_error()

        amount = self._amount_input.text()
        category_id = self._category_combo.currentData()
        description = self._description_input.toPlainText()
        tx_type = self._type_combo.currentData()
        qdate = self._date_edit.date()
        tx_date = date(qdate.year(), qdate.month(), qdate.day())

        try:
            if category_id is None:
                raise ValidationError(
                    "Please create a category first.",
                    {"category": "No category available for this type."},
                )

            if self._is_edit and self._transaction:
                self._result_data = self._service.update(
                    self._user_id,
                    self._transaction.id,
                    amount,
                    category_id,
                    description,
                    tx_type,
                    tx_date,
                )
            else:
                self._result_data = self._service.create(
                    self._user_id,
                    amount,
                    category_id,
                    description,
                    tx_type,
                    tx_date,
                )
            self.accept()
        except ValidationError as exc:
            self._apply_field_errors(exc)
            self._banner.show_error(exc.message)
        except (TransactionNotFoundError, CategoryNotFoundError) as exc:
            self._banner.show_error(exc.message)

    def _apply_field_errors(self, exc: ValidationError) -> None:
        """Map validation errors to form fields."""
        for field, error in exc.field_errors.items():
            if field == "amount":
                self._amount_input.set_error(error)

    @staticmethod
    def _label(text: str) -> QLabel:
        label = QLabel(text)
        label.setStyleSheet(f"""
            color: {Colors.TEXT};
            font-size: 13px;
            font-weight: 600;
        """)
        return label

    @staticmethod
    def _combo_style() -> str:
        return f"""
            QComboBox, QDateEdit {{
                background-color: {Colors.BACKGROUND};
                border: 1px solid {Colors.BORDER};
                border-radius: 8px;
                padding: 10px 14px;
                color: {Colors.TEXT};
                min-height: 20px;
            }}
            QComboBox:focus, QDateEdit:focus {{
                border-color: {Colors.PRIMARY};
            }}
            QComboBox QAbstractItemView {{
                background-color: {Colors.CARD};
                color: {Colors.TEXT};
                selection-background-color: {Colors.PRIMARY};
            }}
        """

    def _apply_styles(self) -> None:
        self.setStyleSheet(f"""
            QDialog {{
                background-color: {Colors.CARD};
            }}
            QPushButton {{
                background-color: {Colors.BACKGROUND};
                border: 1px solid {Colors.BORDER};
                border-radius: 8px;
                padding: 8px 20px;
                color: {Colors.TEXT};
                font-weight: 500;
            }}
            QPushButton:hover {{
                border-color: {Colors.PRIMARY};
            }}
            QPushButton#primaryButton {{
                background-color: {Colors.PRIMARY};
                border: none;
                color: {Colors.TEXT};
                font-weight: 600;
            }}
            QPushButton#primaryButton:hover {{
                background-color: {Colors.SIDEBAR_ACTIVE};
            }}
        """)
