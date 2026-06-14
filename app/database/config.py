"""
Database configuration settings.

Loads connection parameters from centralized application config.
"""

from dataclasses import dataclass

from app.config.app_config import get_app_config


@dataclass(frozen=True)
class DatabaseConfig:
    """Immutable database configuration container."""

    database_url: str
    echo: bool = False

    @classmethod
    def from_env(cls) -> "DatabaseConfig":
        """Build configuration from the global AppConfig."""
        config = get_app_config()
        return cls(database_url=config.database_url, echo=config.db_echo)
