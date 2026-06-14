"""
Login screen view.

Provides username/password form with Remember Me and registration link.
"""

from PySide2.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QCheckBox, QLabel,
)
from PySide2.QtCore import Signal, Qt

from app.services.auth_service import AuthService
from app.services.exceptions import AuthenticationError, ValidationError
from app.services.session_manager import get_session_manager
from app.widgets.auth_card import AuthCard
from app.widgets.form_input import FormInput
from app.widgets.message_banner import MessageBanner
from app.utils.constants import Colors


class LoginView(QWidget):
    """
    Login form view.

    Signals:
        login_success: Emitted with AuthUser after successful login.
        switch_to_register: Emitted when user wants to register.
    """

    login_success = Signal(object)
    switch_to_register = Signal()

    def __init__(self, auth_service: AuthService, parent=None) -> None:
        super().__init__(parent)
        self._auth_service = auth_service
        self._setup_ui()
        self._prefill_remembered_username()

    def _setup_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignCenter)

        card = AuthCard("Sign In", "Enter your credentials to access your account")

        self._banner = MessageBanner()
        card.add_widget(self._banner)

        self._username_input = FormInput("Username", "Enter your username")
        card.add_widget(self._username_input)

        self._password_input = FormInput(
            "Password", "Enter your password", password=True
        )
        card.add_widget(self._password_input)
        self._password_input.input.returnPressed.connect(self._on_login_clicked)

        # Remember Me
        remember_row = QHBoxLayout()
        self._remember_checkbox = QCheckBox("Remember Me")
        self._remember_checkbox.setStyleSheet(f"""
            QCheckBox {{
                color: {Colors.TEXT_MUTED};
                font-size: 13px;
            }}
            QCheckBox::indicator {{
                width: 16px;
                height: 16px;
                border: 1px solid {Colors.BORDER};
                border-radius: 4px;
                background: {Colors.BACKGROUND};
            }}
            QCheckBox::indicator:checked {{
                background: {Colors.PRIMARY};
                border-color: {Colors.PRIMARY};
            }}
        """)
        remember_row.addWidget(self._remember_checkbox)
        remember_row.addStretch()
        card.add_layout(remember_row)

        # Login button
        self._login_btn = QPushButton("Sign In")
        self._login_btn.setObjectName("primaryButton")
        self._login_btn.setCursor(Qt.PointingHandCursor)
        self._login_btn.setFixedHeight(44)
        self._login_btn.setStyleSheet(f"""
            QPushButton#primaryButton {{
                background-color: {Colors.PRIMARY};
                border: none;
                border-radius: 8px;
                color: {Colors.TEXT};
                font-size: 15px;
                font-weight: 600;
            }}
            QPushButton#primaryButton:hover {{
                background-color: {Colors.SIDEBAR_ACTIVE};
            }}
            QPushButton#primaryButton:disabled {{
                background-color: {Colors.BORDER};
                color: {Colors.TEXT_MUTED};
            }}
        """)
        self._login_btn.clicked.connect(self._on_login_clicked)
        card.add_widget(self._login_btn)

        # Register link
        register_row = QHBoxLayout()
        register_row.setAlignment(Qt.AlignCenter)
        register_hint = QLabel("Don't have an account?")
        register_hint.setStyleSheet(f"color: {Colors.TEXT_MUTED}; font-size: 13px;")
        register_row.addWidget(register_hint)

        register_link = QPushButton("Create Account")
        register_link.setFlat(True)
        register_link.setCursor(Qt.PointingHandCursor)
        register_link.setStyleSheet(f"""
            QPushButton {{
                color: {Colors.PRIMARY};
                border: none;
                font-size: 13px;
                font-weight: 600;
                text-decoration: underline;
            }}
            QPushButton:hover {{
                color: {Colors.SIDEBAR_ACTIVE};
            }}
        """)
        register_link.clicked.connect(self._on_register_link_clicked)
        register_row.addWidget(register_link)
        card.add_layout(register_row)

        layout.addWidget(card)

    def _prefill_remembered_username(self) -> None:
        """Pre-fill username if a remembered session exists."""
        username = get_session_manager().get_remembered_username()
        if username:
            self._username_input.set_text(username)
            self._remember_checkbox.setChecked(True)

    def _clear_field_errors(self) -> None:
        """Clear all inline field validation errors."""
        self._username_input.clear_error()
        self._password_input.clear_error()

    def _on_login_clicked(self) -> None:
        """Handle login form submission."""
        self._banner.hide_message()
        self._clear_field_errors()
        self._login_btn.setEnabled(False)
        self._login_btn.setText("Signing in...")

        try:
            result = self._auth_service.login(
                username=self._username_input.text(),
                password=self._password_input.text(),
                remember_me=self._remember_checkbox.isChecked(),
            )
            self._banner.show_success(result.message)
            self.login_success.emit(result.user)
        except ValidationError as exc:
            for field, error in exc.field_errors.items():
                if field == "username":
                    self._username_input.set_error(error)
                elif field == "password":
                    self._password_input.set_error(error)
            self._banner.show_error(exc.message)
        except AuthenticationError as exc:
            self._password_input.set_error(exc.message)
            self._banner.show_error(exc.message)
        except Exception:
            self._banner.show_error("An unexpected error occurred. Please try again.")
        finally:
            self._login_btn.setEnabled(True)
            self._login_btn.setText("Sign In")

    def _on_register_link_clicked(self) -> None:
        """Switch to the registration screen."""
        self._banner.hide_message()
        self._clear_field_errors()
        self.switch_to_register.emit()

    def reset_form(self) -> None:
        """Reset the login form to its initial state."""
        self._password_input.clear()
        self._banner.hide_message()
        self._clear_field_errors()

    def show_success_message(self, message: str) -> None:
        """Display a success banner (e.g. after registration)."""
        self._banner.show_success(message)
