"""
Path utilities for locating application data and assets.

Ensures consistent file paths across development and packaged deployments.
"""

from pathlib import Path


def get_project_root() -> Path:
    """Return the project root directory (parent of the app package)."""
    return Path(__file__).resolve().parent.parent.parent


def get_app_data_dir() -> Path:
    """
    Return the application data directory for SQLite and backups.

    Creates the directory if it does not exist.
    """
    data_dir = get_project_root() / "data"
    data_dir.mkdir(parents=True, exist_ok=True)
    return data_dir


def get_database_path() -> Path:
    """Return the full path to the SQLite database file."""
    return get_app_data_dir() / "expenseiq.db"


def get_session_file_path() -> Path:
    """Return the path to the persisted session file (Remember Me)."""
    return get_app_data_dir() / "session.json"


def get_settings_path() -> Path:
    """Return the path to the application settings JSON file."""
    return get_app_data_dir() / "settings.json"


def get_backups_dir() -> Path:
    """Return the directory for database backups."""
    backups = get_app_data_dir() / "backups"
    backups.mkdir(parents=True, exist_ok=True)
    return backups


def get_logs_dir() -> Path:
    """Return the directory for application log files."""
    logs = get_app_data_dir() / "logs"
    logs.mkdir(parents=True, exist_ok=True)
    return logs


def get_assets_dir() -> Path:
    """Return the path to the assets directory."""
    return Path(__file__).resolve().parent.parent / "assets"
