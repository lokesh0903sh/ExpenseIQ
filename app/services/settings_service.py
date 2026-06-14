"""
Application settings persistence and management.

Stores user preferences locally in JSON format.
"""

import json
import logging
import shutil
from dataclasses import dataclass, asdict, field
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import List, Optional

from app.utils.paths import get_settings_path, get_database_path, get_backups_dir
from app.services.exceptions import ValidationError, ServiceError

logger = logging.getLogger(__name__)


class AppTheme(str, Enum):
    """Available application themes."""

    DARK = "dark"
    LIGHT = "light"

    @property
    def label(self) -> str:
        return {"dark": "Dark", "light": "Light"}[self.value]


@dataclass
class CurrencyOption:
    """Supported currency for display formatting."""

    code: str
    symbol: str
    label: str


CURRENCY_OPTIONS = [
    CurrencyOption("INR", "₹", "Indian Rupee (₹)"),
    CurrencyOption("USD", "$", "US Dollar ($)"),
    CurrencyOption("EUR", "€", "Euro (€)"),
    CurrencyOption("GBP", "£", "British Pound (£)"),
]


@dataclass
class AppSettings:
    """User-configurable application settings."""

    theme: str = AppTheme.DARK.value
    currency_code: str = "INR"
    currency_symbol: str = "₹"
    gemini_api_key: str = ""
    gemini_model: str = "gemini-2.0-flash"

    def masked_gemini_key(self) -> str:
        return self._mask_key(self.gemini_api_key)

    @staticmethod
    def _mask_key(key: str) -> str:
        if not key:
            return ""
        if len(key) <= 4:
            return "****"
        return f"{'*' * (len(key) - 4)}{key[-4:]}"


class SettingsService:
    """
    Loads, saves, and applies application settings.

    Settings are persisted to data/settings.json.
    """

    def __init__(self, settings_path: Optional[Path] = None) -> None:
        self._path = settings_path or get_settings_path()
        self._settings = self._load()

    @property
    def settings(self) -> AppSettings:
        return self._settings

    @property
    def currency_options(self) -> List[CurrencyOption]:
        return list(CURRENCY_OPTIONS)

    def reload(self) -> AppSettings:
        """Reload settings from disk."""
        self._settings = self._load()
        return self._settings

    def save(self, settings: AppSettings) -> AppSettings:
        """Validate and persist settings to disk."""
        self._validate(settings)
        self._settings = settings
        self._write(settings)
        self._apply_currency(settings)
        logger.info("Settings saved to %s", self._path)
        return settings

    def update_theme(self, theme: str) -> AppSettings:
        settings = self._replace(theme=theme)
        return self.save(settings)

    def update_currency(self, currency_code: str) -> AppSettings:
        option = self._find_currency(currency_code)
        if option is None:
            raise ValidationError("Invalid currency selection.")
        settings = self._replace(
            currency_code=option.code,
            currency_symbol=option.symbol,
        )
        return self.save(settings)

    def update_ai_settings(
        self,
        *,
        gemini_api_key: str = "",
        gemini_model: str = "gemini-2.0-flash",
        clear_gemini_key: bool = False,
    ) -> AppSettings:
        current = self._settings
        settings = AppSettings(
            theme=current.theme,
            currency_code=current.currency_code,
            currency_symbol=current.currency_symbol,
            gemini_api_key=(
                "" if clear_gemini_key else
                gemini_api_key or current.gemini_api_key
            ),
            gemini_model=gemini_model or current.gemini_model,
        )
        return self.save(settings)

    def backup_database(self, destination: Optional[str] = None) -> str:
        """
        Create a backup copy of the SQLite database.

        Returns:
            Path to the backup file.
        """
        source = get_database_path()
        if not source.exists():
            raise ServiceError("Database file not found. Nothing to backup.")

        if destination:
            dest_path = Path(destination)
        else:
            backups_dir = get_backups_dir()
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            dest_path = backups_dir / f"expenseiq_backup_{timestamp}.db"

        dest_path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, dest_path)
        logger.info("Database backed up to %s", dest_path)
        return str(dest_path)

    def restore_database(self, source_path: str) -> str:
        """
        Restore the database from a backup file.

        Disposes active connections before overwriting the database file.
        """
        source = Path(source_path)
        if not source.exists():
            raise ValidationError("Backup file not found.")
        if source.suffix.lower() != ".db":
            raise ValidationError("Please select a valid .db backup file.")

        destination = get_database_path()
        from app.database.connection import get_db_manager

        get_db_manager().dispose()
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, destination)
        logger.info("Database restored from %s", source)
        return str(destination)

    def apply_currency(self) -> None:
        """Apply the current currency symbol to formatters."""
        self._apply_currency(self._settings)

    def _replace(self, **kwargs) -> AppSettings:
        data = asdict(self._settings)
        data.update(kwargs)
        return AppSettings(**data)

    def _load(self) -> AppSettings:
        if not self._path.exists():
            settings = AppSettings()
            self._write(settings)
            return settings

        try:
            with open(self._path, "r", encoding="utf-8") as f:
                data = json.load(f)
            return AppSettings(**{k: v for k, v in data.items() if k in AppSettings.__dataclass_fields__})
        except (json.JSONDecodeError, TypeError) as exc:
            logger.warning("Invalid settings file, using defaults: %s", exc)
            return AppSettings()

    def _write(self, settings: AppSettings) -> None:
        self._path.parent.mkdir(parents=True, exist_ok=True)
        with open(self._path, "w", encoding="utf-8") as f:
            json.dump(asdict(settings), f, indent=2)

    @staticmethod
    def _apply_currency(settings: AppSettings) -> None:
        from app.utils import formatters
        formatters.set_currency_symbol(settings.currency_symbol)

    @staticmethod
    def _validate(settings: AppSettings) -> None:
        if settings.theme not in (AppTheme.DARK.value, AppTheme.LIGHT.value):
            raise ValidationError("Invalid theme selection.")

    @staticmethod
    def _find_currency(code: str) -> Optional[CurrencyOption]:
        for option in CURRENCY_OPTIONS:
            if option.code == code:
                return option
        return None


_settings_service: Optional[SettingsService] = None


def get_settings_service() -> SettingsService:
    """Return the global SettingsService singleton."""
    global _settings_service
    if _settings_service is None:
        _settings_service = SettingsService()
    return _settings_service


def reset_settings_service_for_testing() -> None:
    """Reset the settings singleton (for unit tests)."""
    global _settings_service
    _settings_service = None
