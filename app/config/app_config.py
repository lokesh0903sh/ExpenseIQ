"""
Centralized application configuration.

Loads settings from environment variables with sensible defaults.
"""

import os
from dataclasses import dataclass
from enum import Enum
from typing import Optional

from dotenv import load_dotenv

from app.utils.paths import get_database_path, get_project_root

load_dotenv()


class Environment(str, Enum):
    """Deployment environment identifiers."""

    DEVELOPMENT = "development"
    PRODUCTION = "production"
    TESTING = "testing"


@dataclass(frozen=True)
class AppConfig:
    """
    Immutable application configuration container.

    All environment-driven settings are centralized here for production use.
    """

    app_name: str = "ExpenseIQ"
    app_version: str = "1.0.0"
    environment: str = Environment.DEVELOPMENT.value
    debug: bool = False

    # Logging
    log_level: str = "INFO"
    log_to_file: bool = True
    log_file_max_bytes: int = 5_242_880
    log_file_backup_count: int = 5

    # Database
    database_url: str = ""
    db_echo: bool = False

    # AI (env fallbacks — UI settings take priority at runtime)
    gemini_api_key: str = ""
    gemini_model: str = "gemini-2.0-flash"

    @property
    def is_production(self) -> bool:
        return self.environment == Environment.PRODUCTION.value

    @property
    def is_development(self) -> bool:
        return self.environment == Environment.DEVELOPMENT.value

    @classmethod
    def from_env(cls) -> "AppConfig":
        """
        Build configuration from environment variables.

        See `.env.example` for the full list of supported variables.
        """
        default_db_url = f"sqlite:///{get_database_path()}"
        env_name = os.getenv("APP_ENV", "development").lower()

        return cls(
            app_name=os.getenv("APP_NAME", "ExpenseIQ"),
            app_version=os.getenv("APP_VERSION", "1.0.0"),
            environment=env_name,
            debug=os.getenv("APP_DEBUG", "false").lower() == "true",
            log_level=os.getenv("LOG_LEVEL", "INFO").upper(),
            log_to_file=os.getenv("LOG_TO_FILE", "true").lower() == "true",
            log_file_max_bytes=int(os.getenv("LOG_FILE_MAX_BYTES", "5242880")),
            log_file_backup_count=int(os.getenv("LOG_FILE_BACKUP_COUNT", "5")),
            database_url=os.getenv("DATABASE_URL", default_db_url),
            db_echo=os.getenv("DB_ECHO", "false").lower() == "true",
            gemini_api_key=os.getenv("GEMINI_API_KEY", ""),
            gemini_model=os.getenv("GEMINI_MODEL", "gemini-2.0-flash"),
        )


_config: Optional[AppConfig] = None


def get_app_config() -> AppConfig:
    """Return the global AppConfig singleton."""
    global _config
    if _config is None:
        _config = AppConfig.from_env()
    return _config


def reset_app_config_for_testing() -> None:
    """Reset the config singleton (for unit tests)."""
    global _config
    _config = None
