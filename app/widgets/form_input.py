"""
Reusable labeled form input with inline error display.

Used across authentication and settings forms.
"""

from PySide2.QtWidgets import QWidget, QVBoxLayout, QLabel, QLineEdit
from PySide2.QtCore import Qt

from app.utils.constants import Colors


class FormInput(QWidget):
    """
    Labeled text input field with validation error support.

    Signals:
        None (use text() and returnPressed via the inner QLineEdit).
    """

    def __init__(
        self,
        label: str,
        placeholder: str = "",
        *,
        password: bool = False,
        parent=None,
    ) -> None:
        super().__init__(parent)
        self._label_text = label
        self._setup_ui(placeholder, password)

    def _setup_ui(self, placeholder: str, password: bool) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(6)

        self._label = QLabel(self._label_text)
        self._label.setStyleSheet(f"""
            color: {Colors.TEXT};
            font-size: 13px;
            font-weight: 600;
        """)
        layout.addWidget(self._label)

        self._input = QLineEdit()
        self._input.setPlaceholderText(placeholder)
        if password:
            self._input.setEchoMode(QLineEdit.Password)
        self._input.setStyleSheet(f"""
            QLineEdit {{
                background-color: {Colors.BACKGROUND};
                border: 1px solid {Colors.BORDER};
                border-radius: 8px;
                padding: 10px 14px;
                color: {Colors.TEXT};
                font-size: 14px;
            }}
            QLineEdit:focus {{
                border-color: {Colors.PRIMARY};
            }}
        """)
        layout.addWidget(self._input)

        self._error_label = QLabel()
        self._error_label.setStyleSheet(f"color: {Colors.DANGER}; font-size: 12px;")
        self._error_label.setVisible(False)
        layout.addWidget(self._error_label)

    @property
    def input(self) -> QLineEdit:
        """Return the underlying QLineEdit for signal connections."""
        return self._input

    def text(self) -> str:
        """Return the current input text."""
        return self._input.text()

    def set_text(self, text: str) -> None:
        """Set the input text."""
        self._input.setText(text)

    def set_label(self, label: str) -> None:
        """Update the field label text."""
        self._label_text = label
        self._label.setText(label)

    def set_placeholder(self, placeholder: str) -> None:
        """Update the input placeholder text."""
        self._input.setPlaceholderText(placeholder)

    def clear(self) -> None:
        """Clear the input and any error message."""
        self._input.clear()
        self.clear_error()

    def set_error(self, message: str) -> None:
        """Display an inline validation error."""
        self._error_label.setText(message)
        self._error_label.setVisible(True)
        self._input.setStyleSheet(f"""
            QLineEdit {{
                background-color: {Colors.BACKGROUND};
                border: 1px solid {Colors.DANGER};
                border-radius: 8px;
                padding: 10px 14px;
                color: {Colors.TEXT};
                font-size: 14px;
            }}
        """)

    def clear_error(self) -> None:
        """Clear the inline validation error."""
        self._error_label.clear()
        self._error_label.setVisible(False)
        self._input.setStyleSheet(f"""
            QLineEdit {{
                background-color: {Colors.BACKGROUND};
                border: 1px solid {Colors.BORDER};
                border-radius: 8px;
                padding: 10px 14px;
                color: {Colors.TEXT};
                font-size: 14px;
            }}
            QLineEdit:focus {{
                border-color: {Colors.PRIMARY};
            }}
        """)

    def set_focus(self) -> None:
        """Move keyboard focus to this input."""
        self._input.setFocus()
