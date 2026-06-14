"""
Global error handler for uncaught exceptions.

Logs full tracebacks and displays user-friendly error dialogs in the UI.
"""

import logging
import sys
import traceback
from typing import Optional

from app.services.exceptions import ServiceError

logger = logging.getLogger(__name__)


def install_global_error_handler() -> None:
    """Install sys.excepthook and Qt message handler for global error capture."""
    sys.excepthook = _global_exception_hook

    try:
        from PySide2.QtCore import qInstallMessageHandler, QtMsgType

        def qt_handler(mode, context, message):
            if mode == QtMsgType.QtCriticalMsg:
                logger.critical("Qt critical: %s", message)
            elif mode == QtMsgType.QtFatalMsg:
                logger.critical("Qt fatal: %s", message)

        qInstallMessageHandler(qt_handler)
    except ImportError:
        pass


def _global_exception_hook(exc_type, exc_value, exc_tb) -> None:
    """Handle uncaught exceptions — log and show a dialog when possible."""
    if issubclass(exc_type, KeyboardInterrupt):
        sys.__excepthook__(exc_type, exc_value, exc_tb)
        return

    formatted = "".join(traceback.format_exception(exc_type, exc_value, exc_tb))
    logger.critical("Uncaught exception:\n%s", formatted)

    user_message = _user_friendly_message(exc_value)
    _show_error_dialog("Unexpected Error", user_message)


def handle_service_error(error: Exception, *, parent=None) -> str:
    """
    Handle a caught service-layer error with logging and user message.

    Returns:
        User-friendly message string.
    """
    if isinstance(error, ServiceError):
        logger.warning("Service error: %s", error.message)
        return error.message

    logger.exception("Unexpected error: %s", error)
    return "An unexpected error occurred. Please try again or check the logs."


def show_error(parent, title: str, message: str) -> None:
    """Display an error dialog (safe wrapper)."""
    _show_error_dialog(title, message, parent=parent)


def _user_friendly_message(exc: BaseException) -> str:
    if isinstance(exc, ServiceError):
        return exc.message
    return (
        "An unexpected error occurred. The application will attempt to continue.\n\n"
        "If the problem persists, check the log file in the data/logs directory "
        "or contact support."
    )


def _show_error_dialog(title: str, message: str, parent=None) -> None:
    try:
        from PySide2.QtWidgets import QApplication, QMessageBox

        app = QApplication.instance()
        if app is None:
            return

        box = QMessageBox(parent)
        box.setIcon(QMessageBox.Critical)
        box.setWindowTitle(title)
        box.setText(message)
        box.setStandardButtons(QMessageBox.Ok)
        box.exec_()
    except Exception:
        pass
