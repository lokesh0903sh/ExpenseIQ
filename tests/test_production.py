"""Tests for production infrastructure."""

import logging
from pathlib import Path

import pytest
from sqlalchemy import create_engine, inspect

from app.config.app_config import AppConfig, reset_app_config_for_testing
from app.core.logging_config import setup_logging
from app.core.error_handler import handle_service_error
from app.database.migration_service import MigrationService
from app.services.exceptions import ValidationError, ServiceError
from app.database.base import Base
import app.models  # noqa: F401


@pytest.fixture(autouse=True)
def reset_config():
    reset_app_config_for_testing()
    yield
    reset_app_config_for_testing()


class TestAppConfig:
    def test_default_config(self, monkeypatch):
        monkeypatch.delenv("APP_ENV", raising=False)
        config = AppConfig.from_env()
        assert config.app_name == "ExpenseIQ"
        assert config.environment == "development"
        assert config.log_level == "INFO"

    def test_production_env(self, monkeypatch):
        monkeypatch.setenv("APP_ENV", "production")
        monkeypatch.setenv("LOG_LEVEL", "WARNING")
        config = AppConfig.from_env()
        assert config.is_production
        assert config.log_level == "WARNING"

    def test_debug_flag(self, monkeypatch):
        monkeypatch.setenv("APP_DEBUG", "true")
        config = AppConfig.from_env()
        assert config.debug is True


class TestLoggingConfig:
    def test_setup_logging_console(self, tmp_path, monkeypatch):
        monkeypatch.setattr(
            "app.core.logging_config.get_logs_dir", lambda: tmp_path
        )
        config = AppConfig(log_to_file=False, log_level="DEBUG")
        setup_logging(config)

        logger = logging.getLogger("test.expenseiq")
        assert logger.level == logging.NOTSET or logger.getEffectiveLevel() <= logging.DEBUG

    def test_setup_logging_file(self, tmp_path, monkeypatch):
        monkeypatch.setattr(
            "app.core.logging_config.get_logs_dir", lambda: tmp_path
        )
        config = AppConfig(log_to_file=True, log_level="INFO")
        setup_logging(config)

        test_logger = logging.getLogger("test.file")
        test_logger.info("test message")
        log_file = tmp_path / "expenseiq.log"
        assert log_file.exists()


class TestErrorHandler:
    def test_handle_service_error(self):
        msg = handle_service_error(ValidationError("Invalid input"))
        assert msg == "Invalid input"

    def test_handle_generic_error(self):
        msg = handle_service_error(RuntimeError("boom"))
        assert "unexpected error" in msg.lower()


class TestMigrationService:
    def test_migrate_fresh_database(self, tmp_path, monkeypatch):
        db_path = tmp_path / "test.db"
        db_url = f"sqlite:///{db_path}"
        monkeypatch.setenv("DATABASE_URL", db_url)
        reset_app_config_for_testing()

        from app.database.connection import reset_db_manager_for_testing
        reset_db_manager_for_testing()

        service = MigrationService()
        service.run_migrations()

        engine = create_engine(db_url)
        tables = inspect(engine).get_table_names()
        engine.dispose()

        assert "users" in tables
        assert "categories" in tables
        assert "transactions" in tables
        assert "alembic_version" in tables

    def test_stamp_existing_database(self, tmp_path, monkeypatch):
        db_path = tmp_path / "legacy.db"
        db_url = f"sqlite:///{db_path}"
        monkeypatch.setenv("DATABASE_URL", db_url)
        reset_app_config_for_testing()

        from app.database.connection import reset_db_manager_for_testing, get_db_manager
        reset_db_manager_for_testing()

        get_db_manager().init_db()

        service = MigrationService()
        service.run_migrations()

        revision = service.get_current_revision()
        assert revision == "001"
