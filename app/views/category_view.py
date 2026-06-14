"""
Category management view.

Provides a searchable table of categories with add, edit, and delete actions.
"""

from PySide2.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLineEdit,
    QTableWidget, QTableWidgetItem, QHeaderView, QComboBox, QLabel,
    QMessageBox, QAbstractItemView,
)
from PySide2.QtCore import Qt

from app.models.category import CategoryType
from app.services.category_service import CategoryService, CategoryData
from app.services.exceptions import (
    CategoryNotFoundError,
    CategoryInUseError,
)
from app.views.category_dialog import CategoryDialog
from app.widgets.message_banner import MessageBanner
from app.widgets.section_header import SectionHeader
from app.utils.constants import Colors


class CategoryView(QWidget):
    """
    Category management screen with table view and search.

    Supports add, edit, delete, and live search filtering.
    """

    def __init__(
        self,
        category_service: CategoryService | None = None,
        parent=None,
    ) -> None:
        super().__init__(parent)
        self._service = category_service or CategoryService()
        self._categories: list[CategoryData] = []
        self._setup_ui()
        self.refresh()

    def _setup_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(32, 24, 32, 32)
        layout.setSpacing(16)

        layout.addWidget(SectionHeader(
            "Category Management",
            "Organize your income and expense categories",
        ))

        self._banner = MessageBanner()
        layout.addWidget(self._banner)

        layout.addLayout(self._create_toolbar())
        layout.addWidget(self._create_table(), stretch=1)

    def _create_toolbar(self) -> QHBoxLayout:
        """Build search bar, type filter, and add button."""
        toolbar = QHBoxLayout()
        toolbar.setSpacing(12)

        # Search input
        self._search_input = QLineEdit()
        self._search_input.setPlaceholderText("Search categories...")
        self._search_input.setFixedHeight(40)
        self._search_input.setStyleSheet(self._input_style())
        self._search_input.textChanged.connect(self._on_search_changed)
        toolbar.addWidget(self._search_input, stretch=1)

        # Type filter
        filter_label = QLabel("Type:")
        filter_label.setStyleSheet(f"color: {Colors.TEXT_MUTED}; font-weight: 600;")
        toolbar.addWidget(filter_label)

        self._type_filter = QComboBox()
        self._type_filter.addItem("All Types", None)
        self._type_filter.addItem("Income", CategoryType.INCOME)
        self._type_filter.addItem("Expense", CategoryType.EXPENSE)
        self._type_filter.setFixedHeight(40)
        self._type_filter.setStyleSheet(self._combo_style())
        self._type_filter.currentIndexChanged.connect(self._on_search_changed)
        toolbar.addWidget(self._type_filter)

        # Add button
        add_btn = QPushButton("+ Add Category")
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

    def _create_table(self) -> QTableWidget:
        """Create the categories table widget."""
        self._table = QTableWidget()
        self._table.setColumnCount(5)
        self._table.setHorizontalHeaderLabels(
            ["ID", "Name", "Type", "Created", "Actions"]
        )
        self._table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self._table.setSelectionMode(QAbstractItemView.SingleSelection)
        self._table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self._table.setAlternatingRowColors(True)
        self._table.verticalHeader().setVisible(False)
        self._table.setShowGrid(False)

        header = self._table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(1, QHeaderView.Stretch)
        header.setSectionResizeMode(2, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(3, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(4, QHeaderView.ResizeToContents)

        self._table.setStyleSheet(f"""
            QTableWidget {{
                background-color: {Colors.CARD};
                border: 1px solid {Colors.BORDER};
                border-radius: 12px;
                gridline-color: {Colors.BORDER};
                color: {Colors.TEXT};
                font-size: 13px;
            }}
            QTableWidget::item {{
                padding: 8px 12px;
                border-bottom: 1px solid {Colors.BORDER};
            }}
            QTableWidget::item:selected {{
                background-color: {Colors.HOVER};
                color: {Colors.TEXT};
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
        """Reload categories from the service and populate the table."""
        query = self._search_input.text() if hasattr(self, "_search_input") else ""
        type_filter = self._type_filter.currentData() if hasattr(self, "_type_filter") else None

        self._categories = self._service.search(query, category_type=type_filter)
        self._populate_table()

    def _populate_table(self) -> None:
        """Fill the table with current category data."""
        self._table.clearSpans()
        self._table.setRowCount(len(self._categories))

        for row, category in enumerate(self._categories):
            self._table.setItem(row, 0, self._make_item(str(category.id)))
            self._table.setItem(row, 1, self._make_item(category.name))

            type_item = self._make_item(category.type_label)
            type_color = (
                Colors.SUCCESS if category.type == CategoryType.INCOME
                else Colors.DANGER
            )
            type_item.setForeground(self._color(type_color))
            self._table.setItem(row, 2, type_item)

            self._table.setItem(row, 3, self._make_item(category.created_at_display))
            self._table.setCellWidget(row, 4, self._create_action_buttons(category))
            self._table.setRowHeight(row, 48)

        if not self._categories:
            self._table.setRowCount(1)
            empty = self._make_item("No categories found.")
            self._table.setItem(0, 0, empty)
            self._table.setSpan(0, 0, 1, 5)

    def _create_action_buttons(self, category: CategoryData) -> QWidget:
        """Create edit and delete buttons for a table row."""
        widget = QWidget()
        layout = QHBoxLayout(widget)
        layout.setContentsMargins(4, 4, 4, 4)
        layout.setSpacing(6)

        edit_btn = QPushButton("Edit")
        edit_btn.setCursor(Qt.PointingHandCursor)
        edit_btn.setStyleSheet(self._action_btn_style(Colors.PRIMARY))
        edit_btn.clicked.connect(lambda: self._on_edit_clicked(category))
        layout.addWidget(edit_btn)

        delete_btn = QPushButton("Delete")
        delete_btn.setCursor(Qt.PointingHandCursor)
        delete_btn.setStyleSheet(self._action_btn_style(Colors.DANGER))
        delete_btn.clicked.connect(lambda: self._on_delete_clicked(category))
        layout.addWidget(delete_btn)

        return widget

    def _on_search_changed(self) -> None:
        """Re-filter the table when search or type filter changes."""
        self.refresh()

    def _on_add_clicked(self) -> None:
        """Open the add category dialog."""
        dialog = CategoryDialog(self._service, parent=self)
        if dialog.exec_() == CategoryDialog.Accepted:
            self._banner.show_success(
                f"Category '{dialog.result_data.name}' added successfully."
            )
            self.refresh()

    def _on_edit_clicked(self, category: CategoryData) -> None:
        """Open the edit category dialog."""
        dialog = CategoryDialog(self._service, category=category, parent=self)
        if dialog.exec_() == CategoryDialog.Accepted:
            self._banner.show_success(
                f"Category '{dialog.result_data.name}' updated successfully."
            )
            self.refresh()

    def _on_delete_clicked(self, category: CategoryData) -> None:
        """Confirm and delete the selected category."""
        reply = QMessageBox.question(
            self,
            "Delete Category",
            f"Are you sure you want to delete '{category.name}'?\n\n"
            "This action cannot be undone.",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
        )
        if reply != QMessageBox.Yes:
            return

        try:
            message = self._service.delete(category.id)
            self._banner.show_success(message)
            self.refresh()
        except CategoryInUseError as exc:
            self._banner.show_error(exc.message)
        except CategoryNotFoundError as exc:
            self._banner.show_error(exc.message)
            self.refresh()

    @staticmethod
    def _make_item(text: str) -> QTableWidgetItem:
        """Create a read-only table item (table has NoEditTriggers)."""
        return QTableWidgetItem(text)

    @staticmethod
    def _color(hex_color: str):
        """Create a QColor from hex string."""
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
            QLineEdit:focus {{
                border-color: {Colors.PRIMARY};
            }}
        """

    @staticmethod
    def _combo_style() -> str:
        return f"""
            QComboBox {{
                background-color: {Colors.CARD};
                border: 1px solid {Colors.BORDER};
                border-radius: 8px;
                padding: 8px 14px;
                color: {Colors.TEXT};
                min-width: 120px;
            }}
            QComboBox:focus {{
                border-color: {Colors.PRIMARY};
            }}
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
