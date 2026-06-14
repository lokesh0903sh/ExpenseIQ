#!/usr/bin/env python3
"""
ExpenseIQ Application Entry Point.

AI-Powered Personal Finance Management Desktop Application.

Usage:
    python main.py
"""

import sys

from PySide2.QtWidgets import QApplication
from PySide2.QtCore import Qt

from app.config.app_config import get_app_config
from app.core.logging_config import setup_logging
from app.core.error_handler import install_global_error_handler
from app.ui.theme import ThemeManager
from app.controllers.app_controller import ApplicationController
from app.services.settings_service import get_settings_service


def main() -> int:
    """
    Initialize and launch the ExpenseIQ desktop application.

    Returns:
        Exit code (0 for success, non-zero for failure).
    """
    config = get_app_config()
    setup_logging(config)
    install_global_error_handler()

    import logging
    logger = logging.getLogger(__name__)
    logger.info(
        "Starting %s v%s [%s]",
        config.app_name,
        config.app_version,
        config.environment,
    )

    QApplication.setAttribute(Qt.AA_EnableHighDpiScaling, True)
    QApplication.setAttribute(Qt.AA_UseHighDpiPixmaps, True)

    app = QApplication(sys.argv)
    app.setApplicationName(config.app_name)
    app.setApplicationVersion(config.app_version)
    app.setOrganizationName("ExpenseIQ")

    settings_service = get_settings_service()
    settings_service.apply_currency()
    ThemeManager.apply_theme(app, settings_service.settings.theme)

    try:
        controller = ApplicationController(app)
        controller.start()
    except Exception as exc:
        logger.critical("Failed to start application: %s", exc, exc_info=True)
        return 1

    logger.info("Application running.")
    exit_code = app.exec_()
    logger.info("Application exited with code %d.", exit_code)
    return exit_code


if __name__ == "__main__":
    sys.exit(main())
