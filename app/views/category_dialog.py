"""
Category add/edit dialog.

Modal popup for creating and updating categories.
"""

from typing import Optional

from PySide2.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QPushButton, QLabel, QComboBox,
)
from PySide2.QtCore import Qt

from app.models.category import CategoryType
from app.services.category_service import CategoryService, CategoryData
from app.services.exceptions import (
    ValidationError,
    DuplicateCategoryError,
    CategoryNotFoundError,
)
from app.widgets.form_input import FormInput
from app.widgets.message_banner import MessageBanner
from app.utils.constants import Colors


class CategoryDialog(QDialog):
    """
    Modal dialog for adding or editing a category.

    Args:
        service: CategoryService instance.
        category: Existing CategoryData for edit mode; None for add mode.
        parent: Parent widget.
    """

    def __init__(
        self,
        service: CategoryService,
        category: Optional[CategoryData] = None,
        parent=None,
    ) -> None:
        super().__init__(parent)
        self._service = service
        self._category = category
        self._is_edit = category is not None
        self._result_data: Optional[CategoryData] = None

        title = "Edit Category" if self._is_edit else "Add Category"
        self.setWindowTitle(title)
        self.setModal(True)
        self.setMinimumWidth(400)
        self._setup_ui(title)
        self._apply_styles()

        if self._is_edit and category:
            self._name_input.set_text(category.name)
            index = 0 if category.type == CategoryType.INCOME else 1
            self._type_combo.setCurrentIndex(index)

    @property
    def result_data(self) -> Optional[CategoryData]:
        """Return the created/updated category after successful save."""
        return self._result_data

    def _setup_ui(self, title: str) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(16)

        heading = QLabel(title)
        heading.setStyleSheet(f"""
            font-size: 20px;
            font-weight: 700;
            color: {Colors.TEXT};
        """)
        layout.addWidget(heading)

        self._banner = MessageBanner()
        layout.addWidget(self._banner)

        self._name_input = FormInput("Category Name", "e.g. Food, Salary, Travel")
        layout.addWidget(self._name_input)

        type_label = QLabel("Type")
        type_label.setStyleSheet(f"""
            color: {Colors.TEXT};
            font-size: 13px;
            font-weight: 600;
        """)
        layout.addWidget(type_label)

        self._type_combo = QComboBox()
        self._type_combo.addItem("Income", CategoryType.INCOME)
        self._type_combo.addItem("Expense", CategoryType.EXPENSE)
        self._type_combo.setStyleSheet(f"""
            QComboBox {{
                background-color: {Colors.BACKGROUND};
                border: 1px solid {Colors.BORDER};
                border-radius: 8px;
                padding: 10px 14px;
                color: {Colors.TEXT};
            }}
            QComboBox:focus {{
                border-color: {Colors.PRIMARY};
            }}
            QComboBox::drop-down {{
                border: none;
                padding-right: 10px;
            }}
            QComboBox QAbstractItemView {{
                background-color: {Colors.CARD};
                color: {Colors.TEXT};
                selection-background-color: {Colors.PRIMARY};
            }}
        """)
        layout.addWidget(self._type_combo)

        # Buttons
        btn_row = QHBoxLayout()
        btn_row.setSpacing(12)
        btn_row.addStretch()

        cancel_btn = QPushButton("Cancel")
        cancel_btn.setCursor(Qt.PointingHandCursor)
        cancel_btn.setFixedHeight(40)
        cancel_btn.clicked.connect(self.reject)
        btn_row.addWidget(cancel_btn)

        save_label = "Save Changes" if self._is_edit else "Add Category"
        self._save_btn = QPushButton(save_label)
        self._save_btn.setObjectName("primaryButton")
        self._save_btn.setCursor(Qt.PointingHandCursor)
        self._save_btn.setFixedHeight(40)
        self._save_btn.clicked.connect(self._on_save)
        btn_row.addWidget(self._save_btn)

        layout.addLayout(btn_row)

    def _apply_styles(self) -> None:
        """Apply dark theme to the dialog."""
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

    def _on_save(self) -> None:
        """Validate and save the category."""
        self._banner.hide_message()
        self._name_input.clear_error()

        name = self._name_input.text()
        category_type = self._type_combo.currentData()

        try:
            if self._is_edit and self._category:
                self._result_data = self._service.update(
                    self._category.id, name, category_type
                )
            else:
                self._result_data = self._service.create(name, category_type)
            self.accept()
        except ValidationError as exc:
            for field, error in exc.field_errors.items():
                if field == "name":
                    self._name_input.set_error(error)
            self._banner.show_error(exc.message)
        except DuplicateCategoryError as exc:
            self._name_input.set_error(exc.message)
            self._banner.show_error(exc.message)
        except CategoryNotFoundError as exc:
            self._banner.show_error(exc.message)
