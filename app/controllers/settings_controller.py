"""
Settings controller (Controller layer).

Coordinates settings persistence, theme application, and database backup.
"""

from PySide2.QtWidgets import QApplication
from PySide2.QtCore import QObject, Signal

from app.services.settings_service import (
    SettingsService,
    AppSettings,
    AppTheme,
    get_settings_service,
)
from app.ui.theme import ThemeManager
from app.services.exceptions import ValidationError, ServiceError


class SettingsController(QObject):
    """
    MVC controller for the settings module.

    Signals:
        settings_changed: Emitted after settings are saved.
        theme_changed: Emitted when the theme is updated.
        data_restored: Emitted after a database restore (views should refresh).
    """

    settings_changed = Signal()
    theme_changed = Signal(str)
    data_restored = Signal()

    def __init__(self, service: SettingsService | None = None) -> None:
        super().__init__()
        self._service = service or get_settings_service()

    @property
    def settings(self) -> AppSettings:
        return self._service.settings

    @property
    def currency_options(self):
        return self._service.currency_options

    def get_settings(self) -> AppSettings:
        return self._service.reload()

    def save_theme(self, theme: str) -> None:
        settings = self._service.update_theme(theme)
        self._apply_theme(theme)
        self.theme_changed.emit(settings.theme)
        self.settings_changed.emit()

    def save_currency(self, currency_code: str) -> None:
        self._service.update_currency(currency_code)
        self.settings_changed.emit()

    def save_ai_settings(
        self,
        *,
        gemini_api_key: str = "",
        gemini_model: str = "",
        clear_gemini_key: bool = False,
    ) -> None:
        self._service.update_ai_settings(
            gemini_api_key=gemini_api_key,
            gemini_model=gemini_model,
            clear_gemini_key=clear_gemini_key,
        )
        self.settings_changed.emit()

    def backup_database(self, destination: str | None = None) -> str:
        return self._service.backup_database(destination)

    def restore_database(self, source_path: str) -> str:
        path = self._service.restore_database(source_path)
        self.data_restored.emit()
        self.settings_changed.emit()
        return path

    def apply_saved_theme(self, app: QApplication) -> None:
        """Apply the persisted theme on application startup."""
        self._apply_theme(self._service.settings.theme)

    def _apply_theme(self, theme: str) -> None:
        app = QApplication.instance()
        if app is not None:
            ThemeManager.apply_theme(app, theme)
