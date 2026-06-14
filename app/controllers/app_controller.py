"""
Application controller.

Orchestrates authentication flow, main window lifecycle, and logout.
"""

import logging
from typing import Optional

from PySide2.QtWidgets import QApplication, QMessageBox

from app.services.app_service import AppService
from app.services.auth_service import AuthService
from app.services.session_manager import AuthUser
from app.views.auth_window import AuthWindow
from app.views.main_window import MainWindow

logger = logging.getLogger(__name__)


class ApplicationController:
    """
    Central controller managing window transitions and session state.

    Handles: database init → auth gate → main window → logout loop.
    """

    def __init__(self, qt_app: QApplication) -> None:
        self._app = qt_app
        self._auth_service = AuthService()
        self._auth_window: Optional[AuthWindow] = None
        self._main_window: Optional[MainWindow] = None

    def start(self) -> None:
        """Initialize the database and begin the authentication flow."""
        app_service = AppService()
        app_service.initialize_database()

        # Attempt auto-login from Remember Me session
        auto_result = self._auth_service.try_auto_login()
        if auto_result is not None:
            logger.info("Auto-login successful.")
            self._open_main_window(auto_result.user)
        else:
            self._open_auth_window()

    def _open_auth_window(self) -> None:
        """Display the authentication window."""
        self._auth_window = AuthWindow(self._auth_service)
        self._auth_window.authenticated.connect(self._on_authenticated)
        self._auth_window.show()

    def _on_authenticated(self, user: AuthUser) -> None:
        """Handle successful login or registration."""
        if self._auth_window is not None:
            self._auth_window.close()
            self._auth_window = None
        self._open_main_window(user)

    def _open_main_window(self, user: AuthUser) -> None:
        """Display the main application window for the authenticated user."""
        self._main_window = MainWindow(user, self._auth_service)
        self._main_window.logout_requested.connect(self._on_logout)
        self._main_window.show()

    def _on_logout(self) -> None:
        """Handle user logout with confirmation dialog."""
        reply = QMessageBox.question(
            None,
            "Sign Out",
            "Are you sure you want to sign out?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
        )
        if reply != QMessageBox.Yes:
            return

        self._auth_service.logout()

        if self._main_window is not None:
            self._main_window.close()
            self._main_window = None

        self._open_auth_window()
        logger.info("User signed out, auth window reopened.")
