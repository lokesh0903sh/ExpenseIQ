"""
Savings goal add/edit dialog.

Modal popup for creating and updating savings goals.
"""

from datetime import date, datetime
from typing import Optional

from PySide2.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QPushButton, QLabel, QDateEdit,
)
from PySide2.QtCore import Qt, QDate

from app.services.goal_service import GoalService, GoalData
from app.services.exceptions import ValidationError, GoalNotFoundError
from app.widgets.form_input import FormInput
from app.widgets.message_banner import MessageBanner
from app.utils.constants import Colors


class GoalDialog(QDialog):
    """
    Modal dialog for adding or editing a savings goal.

    Args:
        service: GoalService instance.
        goal: Existing GoalData for edit mode; None for add.
        parent: Parent widget.
    """

    def __init__(
        self,
        service: GoalService,
        goal: Optional[GoalData] = None,
        parent=None,
    ) -> None:
        super().__init__(parent)
        self._service = service
        self._goal = goal
        self._is_edit = goal is not None
        self._result = None

        title = "Edit Goal" if self._is_edit else "Create Goal"
        self.setWindowTitle(title)
        self.setModal(True)
        self.setMinimumWidth(420)
        self._setup_ui(title)
        self._apply_styles()

        if self._is_edit and goal:
            self._populate_form(goal)

    @property
    def result(self):
        """Return GoalSaveResult after successful save."""
        return self._result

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

        self._name_input = FormInput("Goal Name", "e.g. Emergency Fund, Vacation")
        layout.addWidget(self._name_input)

        self._target_input = FormInput("Target Amount", "e.g. 50000")
        layout.addWidget(self._target_input)

        self._current_input = FormInput("Current Amount", "e.g. 10000")
        layout.addWidget(self._current_input)

        layout.addWidget(self._label("Target Date"))
        self._date_edit = QDateEdit()
        self._date_edit.setCalendarPopup(True)
        self._date_edit.setDate(QDate.currentDate().addMonths(6))
        self._date_edit.setDisplayFormat("dd MMM yyyy")
        self._date_edit.setMinimumDate(QDate.currentDate())
        self._date_edit.setStyleSheet(self._date_style())
        layout.addWidget(self._date_edit)

        btn_row = QHBoxLayout()
        btn_row.addStretch()

        cancel_btn = QPushButton("Cancel")
        cancel_btn.setFixedHeight(40)
        cancel_btn.clicked.connect(self.reject)
        btn_row.addWidget(cancel_btn)

        save_label = "Save Changes" if self._is_edit else "Create Goal"
        save_btn = QPushButton(save_label)
        save_btn.setObjectName("primaryButton")
        save_btn.setFixedHeight(40)
        save_btn.clicked.connect(self._on_save)
        btn_row.addWidget(save_btn)

        layout.addLayout(btn_row)

    def _populate_form(self, goal: GoalData) -> None:
        self._name_input.set_text(goal.name)
        self._target_input.set_text(str(goal.target_amount))
        self._current_input.set_text(str(goal.current_amount))
        qdate = QDate(goal.target_date.year, goal.target_date.month, goal.target_date.day)
        self._date_edit.setDate(qdate)
        # Allow past target dates when editing existing goals
        self._date_edit.setMinimumDate(QDate(2000, 1, 1))

    def _on_save(self) -> None:
        self._banner.hide_message()
        self._clear_errors()

        name = self._name_input.text()
        target = self._target_input.text()
        current = self._current_input.text()
        qdate = self._date_edit.date()
        target_date = date(qdate.year(), qdate.month(), qdate.day())

        try:
            if self._is_edit and self._goal:
                self._result = self._service.update(
                    self._goal.id, name, target, current, target_date
                )
            else:
                self._result = self._service.create(name, target, current, target_date)
            self.accept()
        except ValidationError as exc:
            field_map = {
                "name": self._name_input,
                "target_amount": self._target_input,
                "current_amount": self._current_input,
            }
            for field, error in exc.field_errors.items():
                widget = field_map.get(field)
                if widget:
                    widget.set_error(error)
            self._banner.show_error(exc.message)
        except GoalNotFoundError as exc:
            self._banner.show_error(exc.message)

    def _clear_errors(self) -> None:
        self._name_input.clear_error()
        self._target_input.clear_error()
        self._current_input.clear_error()

    @staticmethod
    def _label(text: str) -> QLabel:
        label = QLabel(text)
        label.setStyleSheet(f"""
            color: {Colors.TEXT}; font-size: 13px; font-weight: 600;
        """)
        return label

    @staticmethod
    def _date_style() -> str:
        return f"""
            QDateEdit {{
                background-color: {Colors.BACKGROUND};
                border: 1px solid {Colors.BORDER};
                border-radius: 8px;
                padding: 10px 14px;
                color: {Colors.TEXT};
            }}
            QDateEdit:focus {{ border-color: {Colors.PRIMARY}; }}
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
