"""
Transaction management view.

Provides a searchable, filterable table of transactions with CRUD actions.
"""

from datetime import date

from PySide2.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLineEdit,
    QTableWidget, QTableWidgetItem, QHeaderView, QComboBox, QLabel,
    QMessageBox, QAbstractItemView, QDateEdit, QCheckBox,
)
from PySide2.QtCore import Signal, Qt, QDate

from app.models.transaction import TransactionType
from app.services.transaction_service import TransactionService, TransactionData
from app.services.category_service import CategoryService
from app.services.session_manager import AuthUser
from app.services.exceptions import TransactionNotFoundError
from app.views.transaction_dialog import TransactionDialog
from app.widgets.message_banner import MessageBanner
from app.widgets.section_header import SectionHeader
from app.utils.constants import Colors


class TransactionView(QWidget):
    """
    Transaction management screen with table, search, and filters.

    Signals:
        data_changed: Emitted after add, update, or delete (for dashboard refresh).
    """

    data_changed = Signal()

    def __init__(
        self,
        user: AuthUser,
        transaction_service: TransactionService | None = None,
        category_service: CategoryService | None = None,
        parent=None,
    ) -> None:
        super().__init__(parent)
        self._user = user
        self._service = transaction_service or TransactionService()
        self._category_service = category_service or CategoryService()
        self._transactions: list[TransactionData] = []
        self._setup_ui()
        self.refresh()

    def _setup_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(32, 24, 32, 32)
        layout.setSpacing(16)

        layout.addWidget(SectionHeader(
            "Transaction Management",
            "Track your income and expenses",
        ))

        self._banner = MessageBanner()
        layout.addWidget(self._banner)

        layout.addLayout(self._create_filters_row_1())
        layout.addLayout(self._create_filters_row_2())
        layout.addWidget(self._create_table(), stretch=1)

    def _create_filters_row_1(self) -> QHBoxLayout:
        """Search bar, type filter, and category filter."""
        row = QHBoxLayout()
        row.setSpacing(12)

        self._search_input = QLineEdit()
        self._search_input.setPlaceholderText("Search by description or category...")
        self._search_input.setFixedHeight(40)
        self._search_input.setStyleSheet(self._input_style())
        self._search_input.textChanged.connect(self.refresh)
        row.addWidget(self._search_input, stretch=2)

        row.addWidget(self._filter_label("Type:"))
        self._type_filter = QComboBox()
        self._type_filter.addItem("All Types", None)
        self._type_filter.addItem("Income", TransactionType.INCOME)
        self._type_filter.addItem("Expense", TransactionType.EXPENSE)
        self._type_filter.setFixedHeight(40)
        self._type_filter.setStyleSheet(self._combo_style())
        self._type_filter.currentIndexChanged.connect(self._on_type_filter_changed)
        row.addWidget(self._type_filter)

        row.addWidget(self._filter_label("Category:"))
        self._category_filter = QComboBox()
        self._category_filter.setFixedHeight(40)
        self._category_filter.setStyleSheet(self._combo_style())
        self._category_filter.currentIndexChanged.connect(self.refresh)
        row.addWidget(self._category_filter)

        self._load_category_filter()
        return row

    def _create_filters_row_2(self) -> QHBoxLayout:
        """Date filters, clear button, and add button."""
        row = QHBoxLayout()
        row.setSpacing(12)

        self._date_filter_check = QCheckBox("Filter by date")
        self._date_filter_check.setStyleSheet(f"color: {Colors.TEXT_MUTED}; font-weight: 600;")
        self._date_filter_check.toggled.connect(self._on_date_filter_toggled)
        row.addWidget(self._date_filter_check)

        row.addWidget(self._filter_label("From:"))
        self._date_from = QDateEdit()
        self._date_from.setCalendarPopup(True)
        self._date_from.setDate(QDate.currentDate().addMonths(-1))
        self._date_from.setDisplayFormat("dd MMM yyyy")
        self._date_from.setFixedHeight(40)
        self._date_from.setEnabled(False)
        self._date_from.setStyleSheet(self._combo_style())
        self._date_from.dateChanged.connect(self.refresh)
        row.addWidget(self._date_from)

        row.addWidget(self._filter_label("To:"))
        self._date_to = QDateEdit()
        self._date_to.setCalendarPopup(True)
        self._date_to.setDate(QDate.currentDate())
        self._date_to.setDisplayFormat("dd MMM yyyy")
        self._date_to.setFixedHeight(40)
        self._date_to.setEnabled(False)
        self._date_to.setStyleSheet(self._combo_style())
        self._date_to.dateChanged.connect(self.refresh)
        row.addWidget(self._date_to)

        row.addStretch()

        clear_btn = QPushButton("Clear Filters")
        clear_btn.setCursor(Qt.PointingHandCursor)
        clear_btn.setFixedHeight(40)
        clear_btn.clicked.connect(self._clear_filters)
        row.addWidget(clear_btn)

        add_btn = QPushButton("+ Add Transaction")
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
        row.addWidget(add_btn)

        return row

    def _create_table(self) -> QTableWidget:
        self._table = QTableWidget()
        self._table.setColumnCount(7)
        self._table.setHorizontalHeaderLabels(
            ["ID", "Date", "Type", "Category", "Description", "Amount", "Actions"]
        )
        self._table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self._table.setSelectionMode(QAbstractItemView.SingleSelection)
        self._table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self._table.setAlternatingRowColors(True)
        self._table.verticalHeader().setVisible(False)
        self._table.setShowGrid(False)

        header = self._table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(1, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(2, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(3, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(4, QHeaderView.Stretch)
        header.setSectionResizeMode(5, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(6, QHeaderView.ResizeToContents)

        self._table.setStyleSheet(f"""
            QTableWidget {{
                background-color: {Colors.CARD};
                border: 1px solid {Colors.BORDER};
                border-radius: 12px;
                color: {Colors.TEXT};
                font-size: 13px;
            }}
            QTableWidget::item {{
                padding: 8px 12px;
                border-bottom: 1px solid {Colors.BORDER};
            }}
            QTableWidget::item:selected {{
                background-color: {Colors.HOVER};
            }}
            QTableWidget::item:alternate {{
                background-color: rgba(15, 23, 42, 0.4);
            }}
            QHeaderView::section {{
                background-color: {Colors.SIDEBAR};
                color: {Colors.TEXT_MUTED};
                font-weight: 700;
                font-size: 12px;
                padding: 10px 12px;
                border: none;
                border-bottom: 1px solid {Colors.BORDER};
            }}
        """)
        return self._table

    def refresh(self) -> None:
        """Reload transactions from the service using current filters."""
        query = self._search_input.text() if hasattr(self, "_search_input") else ""
        category_id = self._category_filter.currentData() if hasattr(self, "_category_filter") else None
        tx_type = self._type_filter.currentData() if hasattr(self, "_type_filter") else None

        date_from = None
        date_to = None
        if hasattr(self, "_date_filter_check") and self._date_filter_check.isChecked():
            qf = self._date_from.date()
            qt = self._date_to.date()
            date_from = date(qf.year(), qf.month(), qf.day())
            date_to = date(qt.year(), qt.month(), qt.day())

        self._transactions = self._service.search(
            self._user.id,
            query=query,
            category_id=category_id,
            transaction_type=tx_type,
            date_from=date_from,
            date_to=date_to,
        )
        self._populate_table()

    def _populate_table(self) -> None:
        self._table.clearSpans()
        self._table.setRowCount(len(self._transactions))

        for row, tx in enumerate(self._transactions):
            self._table.setItem(row, 0, QTableWidgetItem(str(tx.id)))
            self._table.setItem(row, 1, QTableWidgetItem(tx.date_display))

            type_item = QTableWidgetItem(tx.type_label)
            color = (
                Colors.SUCCESS if tx.transaction_type == TransactionType.INCOME
                else Colors.DANGER
            )
            type_item.setForeground(self._color(color))
            self._table.setItem(row, 2, type_item)

            self._table.setItem(row, 3, QTableWidgetItem(tx.category_name))
            self._table.setItem(row, 4, QTableWidgetItem(tx.description or "—"))

            amount_item = QTableWidgetItem(tx.amount_display)
            amount_item.setForeground(self._color(color))
            self._table.setItem(row, 5, amount_item)

            self._table.setCellWidget(row, 6, self._create_action_buttons(tx))
            self._table.setRowHeight(row, 48)

        if not self._transactions:
            self._table.setRowCount(1)
            empty = QTableWidgetItem("No transactions found.")
            self._table.setItem(0, 0, empty)
            self._table.setSpan(0, 0, 1, 7)

    def _create_action_buttons(self, tx: TransactionData) -> QWidget:
        widget = QWidget()
        layout = QHBoxLayout(widget)
        layout.setContentsMargins(4, 4, 4, 4)
        layout.setSpacing(6)

        edit_btn = QPushButton("Edit")
        edit_btn.setCursor(Qt.PointingHandCursor)
        edit_btn.setStyleSheet(self._action_btn_style(Colors.PRIMARY))
        edit_btn.clicked.connect(lambda: self._on_edit_clicked(tx))
        layout.addWidget(edit_btn)

        delete_btn = QPushButton("Delete")
        delete_btn.setCursor(Qt.PointingHandCursor)
        delete_btn.setStyleSheet(self._action_btn_style(Colors.DANGER))
        delete_btn.clicked.connect(lambda: self._on_delete_clicked(tx))
        layout.addWidget(delete_btn)

        return widget

    def _load_category_filter(self) -> None:
        """Populate category filter dropdown."""
        self._category_filter.blockSignals(True)
        self._category_filter.clear()
        self._category_filter.addItem("All Categories", None)

        tx_type = self._type_filter.currentData()
        if tx_type is None:
            categories = self._category_service.get_all()
        else:
            from app.models.category import CategoryType
            cat_type = (
                CategoryType.INCOME
                if tx_type == TransactionType.INCOME
                else CategoryType.EXPENSE
            )
            categories = self._category_service.search(category_type=cat_type)

        for cat in categories:
            self._category_filter.addItem(cat.name, cat.id)

        self._category_filter.blockSignals(False)

    def _on_type_filter_changed(self) -> None:
        """Reload category filter when type changes."""
        self._load_category_filter()
        self.refresh()

    def _on_date_filter_toggled(self, checked: bool) -> None:
        self._date_from.setEnabled(checked)
        self._date_to.setEnabled(checked)
        self.refresh()

    def _clear_filters(self) -> None:
        """Reset all filters to defaults."""
        self._search_input.blockSignals(True)
        self._type_filter.blockSignals(True)
        self._category_filter.blockSignals(True)
        self._date_filter_check.blockSignals(True)

        self._search_input.clear()
        self._type_filter.setCurrentIndex(0)
        self._date_filter_check.setChecked(False)
        self._date_from.setEnabled(False)
        self._date_to.setEnabled(False)
        self._load_category_filter()

        self._search_input.blockSignals(False)
        self._type_filter.blockSignals(False)
        self._category_filter.blockSignals(False)
        self._date_filter_check.blockSignals(False)
        self.refresh()

    def _on_add_clicked(self) -> None:
        dialog = TransactionDialog(
            self._service, self._category_service, self._user.id, parent=self
        )
        if dialog.exec_() == TransactionDialog.Accepted:
            self._banner.show_success("Transaction added successfully.")
            self.refresh()
            self.data_changed.emit()

    def _on_edit_clicked(self, tx: TransactionData) -> None:
        dialog = TransactionDialog(
            self._service,
            self._category_service,
            self._user.id,
            transaction=tx,
            parent=self,
        )
        if dialog.exec_() == TransactionDialog.Accepted:
            self._banner.show_success("Transaction updated successfully.")
            self.refresh()
            self.data_changed.emit()

    def _on_delete_clicked(self, tx: TransactionData) -> None:
        label = tx.description or tx.category_name
        reply = QMessageBox.question(
            self,
            "Delete Transaction",
            f"Are you sure you want to delete this transaction?\n\n"
            f"{tx.type_label}: {tx.amount_display} — {label}",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
        )
        if reply != QMessageBox.Yes:
            return

        try:
            message = self._service.delete(self._user.id, tx.id)
            self._banner.show_success(message)
            self.refresh()
            self.data_changed.emit()
        except TransactionNotFoundError as exc:
            self._banner.show_error(exc.message)
            self.refresh()

    @staticmethod
    def _filter_label(text: str) -> QLabel:
        label = QLabel(text)
        label.setStyleSheet(f"color: {Colors.TEXT_MUTED}; font-weight: 600;")
        return label

    @staticmethod
    def _color(hex_color: str):
        from PySide2.QtGui import QColor
        return QColor(hex_color)

    @staticmethod
    def _input_style() -> str:
        return f"""
            QLineEdit {{
                background-color: {Colors.CARD};
                border: 1px solid {Colors.BORDER};
                border-radius: 8px;
                padding: 8px 14px;
                color: {Colors.TEXT};
            }}
            QLineEdit:focus {{ border-color: {Colors.PRIMARY}; }}
        """

    @staticmethod
    def _combo_style() -> str:
        return f"""
            QComboBox, QDateEdit {{
                background-color: {Colors.CARD};
                border: 1px solid {Colors.BORDER};
                border-radius: 8px;
                padding: 8px 14px;
                color: {Colors.TEXT};
                min-width: 110px;
            }}
            QComboBox:focus, QDateEdit:focus {{ border-color: {Colors.PRIMARY}; }}
            QComboBox QAbstractItemView {{
                background-color: {Colors.CARD};
                color: {Colors.TEXT};
                selection-background-color: {Colors.PRIMARY};
            }}
        """

    @staticmethod
    def _action_btn_style(color: str) -> str:
        return f"""
            QPushButton {{
                background-color: transparent;
                border: 1px solid {color};
                border-radius: 6px;
                color: {color};
                font-size: 12px;
                font-weight: 600;
                padding: 4px 12px;
            }}
            QPushButton:hover {{
                background-color: {color};
                color: {Colors.TEXT};
            }}
        """
