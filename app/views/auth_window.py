"""
Authentication window.

Hosts login and registration views in a stacked layout.
Acts as the application gate before the main window is shown.
"""

from PySide2.QtWidgets import QWidget, QVBoxLayout, QStackedWidget
from PySide2.QtCore import Signal

from app.views.base_window import BaseWindow
from app.views.login_view import LoginView
from app.views.register_view import RegisterView
from app.services.auth_service import AuthService
from app.services.session_manager import AuthUser
from app.utils.constants import AppConstants, Colors


class AuthWindow(BaseWindow):
    """
    Authentication gate window with login and registration screens.

    Signals:
        authenticated: Emitted with AuthUser when login succeeds.
    """

    authenticated = Signal(object)

    def __init__(self, auth_service: AuthService, parent=None) -> None:
        self._auth_service = auth_service
        super().__init__(parent)

    def _configure_window(self) -> None:
        """Override base window config for a compact auth dialog."""
        self.setWindowTitle(f"{AppConstants.APP_NAME} — Sign In")
        self.setMinimumSize(480, 600)
        self.resize(520, 680)
        self._center_on_screen()

    def _setup_ui(self) -> None:
        """Build the stacked login/register layout."""
        central = QWidget()
        central.setStyleSheet(f"background-color: {Colors.BACKGROUND};")
        self.setCentralWidget(central)

        layout = QVBoxLayout(central)
        layout.setContentsMargins(0, 0, 0, 0)

        self._stack = QStackedWidget()
        layout.addWidget(self._stack)

        self._login_view = LoginView(self._auth_service)
        self._register_view = RegisterView(self._auth_service)

        self._stack.addWidget(self._login_view)
        self._stack.addWidget(self._register_view)

        # Wire navigation between views
        self._login_view.switch_to_register.connect(self._show_register)
        self._register_view.switch_to_login.connect(self._show_login)
        self._register_view.register_success.connect(self._on_register_success)
        self._login_view.login_success.connect(self._on_login_success)

        self._stack.setCurrentWidget(self._login_view)

    def _show_register(self) -> None:
        """Switch to the registration view."""
        self.setWindowTitle(f"{AppConstants.APP_NAME} — Create Account")
        self._register_view.reset_form()
        self._stack.setCurrentWidget(self._register_view)

    def _show_login(self) -> None:
        """Switch to the login view."""
        self.setWindowTitle(f"{AppConstants.APP_NAME} — Sign In")
        self._login_view.reset_form()
        self._stack.setCurrentWidget(self._login_view)

    def _on_register_success(self, message: str) -> None:
        """After registration, return to login with a success message."""
        self._show_login()
        self._login_view.show_success_message(message)

    def _on_login_success(self, user: AuthUser) -> None:
        """Emit authenticated signal and close the auth window."""
        self.authenticated.emit(user)

    def try_auto_login(self) -> bool:
        """
        Attempt automatic login from a remembered session.

        Returns:
            True if auto-login succeeded and authenticated was emitted.
        """
        result = self._auth_service.try_auto_login()
        if result is not None:
            self.authenticated.emit(result.user)
            return True
        return False
