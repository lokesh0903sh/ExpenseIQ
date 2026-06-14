"""
Registration screen view.

Provides account creation form with validation and login link.
"""

from PySide2.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLabel
from PySide2.QtCore import Signal, Qt

from app.services.auth_service import AuthService
from app.services.exceptions import UserAlreadyExistsError, ValidationError
from app.widgets.auth_card import AuthCard
from app.widgets.form_input import FormInput
from app.widgets.message_banner import MessageBanner
from app.utils.constants import Colors


class RegisterView(QWidget):
    """
    User registration form view.

    Signals:
        register_success: Emitted with success message after account creation.
        switch_to_login: Emitted when user wants to return to login.
    """

    register_success = Signal(str)
    switch_to_login = Signal()

    def __init__(self, auth_service: AuthService, parent=None) -> None:
        super().__init__(parent)
        self._auth_service = auth_service
        self._setup_ui()

    def _setup_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignCenter)

        card = AuthCard(
            "Create Account",
            "Join ExpenseIQ to start managing your finances",
        )

        self._banner = MessageBanner()
        card.add_widget(self._banner)

        self._username_input = FormInput("Username", "Choose a username")
        card.add_widget(self._username_input)

        self._email_input = FormInput("Email", "Enter your email address")
        card.add_widget(self._email_input)

        self._password_input = FormInput(
            "Password", "Create a password (min. 8 characters)", password=True
        )
        card.add_widget(self._password_input)

        self._confirm_input = FormInput(
            "Confirm Password", "Re-enter your password", password=True
        )
        card.add_widget(self._confirm_input)
        self._confirm_input.input.returnPressed.connect(self._on_register_clicked)

        # Register button
        self._register_btn = QPushButton("Create Account")
        self._register_btn.setObjectName("primaryButton")
        self._register_btn.setCursor(Qt.PointingHandCursor)
        self._register_btn.setFixedHeight(44)
        self._register_btn.setStyleSheet(f"""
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
        self._register_btn.clicked.connect(self._on_register_clicked)
        card.add_widget(self._register_btn)

        # Login link
        login_row = QHBoxLayout()
        login_row.setAlignment(Qt.AlignCenter)
        login_hint = QLabel("Already have an account?")
        login_hint.setStyleSheet(f"color: {Colors.TEXT_MUTED}; font-size: 13px;")
        login_row.addWidget(login_hint)

        login_link = QPushButton("Sign In")
        login_link.setFlat(True)
        login_link.setCursor(Qt.PointingHandCursor)
        login_link.setStyleSheet(f"""
            QPushButton {{
                color: {Colors.PRIMARY};
                border: none;
                font-size: 13px;
                font-weight: 600;
            }}
            QPushButton:hover {{
                color: {Colors.SIDEBAR_ACTIVE};
            }}
        """)
        login_link.clicked.connect(self._on_login_link_clicked)
        login_row.addWidget(login_link)
        card.add_layout(login_row)

        layout.addWidget(card)

    def _clear_field_errors(self) -> None:
        """Clear all inline field validation errors."""
        self._username_input.clear_error()
        self._email_input.clear_error()
        self._password_input.clear_error()
        self._confirm_input.clear_error()

    def _on_register_clicked(self) -> None:
        """Handle registration form submission."""
        self._banner.hide_message()
        self._clear_field_errors()
        self._register_btn.setEnabled(False)
        self._register_btn.setText("Creating account...")

        try:
            result = self._auth_service.register(
                username=self._username_input.text(),
                email=self._email_input.text(),
                password=self._password_input.text(),
                confirm_password=self._confirm_input.text(),
            )
            self._banner.show_success(result.message)
            self.register_success.emit(result.message)
        except ValidationError as exc:
            field_map = {
                "username": self._username_input,
                "email": self._email_input,
                "password": self._password_input,
                "confirm_password": self._confirm_input,
            }
            for field, error in exc.field_errors.items():
                widget = field_map.get(field)
                if widget:
                    widget.set_error(error)
            self._banner.show_error(exc.message)
        except UserAlreadyExistsError as exc:
            self._banner.show_error(exc.message)
        except Exception:
            self._banner.show_error("An unexpected error occurred. Please try again.")
        finally:
            self._register_btn.setEnabled(True)
            self._register_btn.setText("Create Account")

    def _on_login_link_clicked(self) -> None:
        """Switch back to the login screen."""
        self._banner.hide_message()
        self._clear_field_errors()
        self.switch_to_login.emit()

    def reset_form(self) -> None:
        """Clear all registration form fields."""
        self._username_input.clear()
        self._email_input.clear()
        self._password_input.clear()
        self._confirm_input.clear()
        self._banner.hide_message()
