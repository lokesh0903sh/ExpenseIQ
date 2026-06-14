"""Tests for settings service."""

import json
from pathlib import Path

import pytest

from app.services.settings_service import (
    SettingsService,
    AppSettings,
    reset_settings_service_for_testing,
)
from app.services.exceptions import ValidationError
from app.utils import formatters


@pytest.fixture
def settings_path(tmp_path):
    return tmp_path / "settings.json"


@pytest.fixture
def settings_service(settings_path):
    reset_settings_service_for_testing()
    return SettingsService(settings_path)


@pytest.fixture
def db_paths(tmp_path, monkeypatch):
    db_file = tmp_path / "expenseiq.db"
    db_file.write_bytes(b"sqlite-db-content")
    backups_dir = tmp_path / "backups"
    backups_dir.mkdir()

    monkeypatch.setattr("app.services.settings_service.get_database_path", lambda: db_file)
    monkeypatch.setattr("app.services.settings_service.get_backups_dir", lambda: backups_dir)
    return db_file, backups_dir


class TestSettingsService:
    def test_default_settings_created(self, settings_service, settings_path):
        assert settings_path.exists()
        settings = settings_service.settings
        assert settings.theme == "dark"
        assert settings.currency_code == "INR"
        assert settings.currency_symbol == "₹"

    def test_save_and_reload_theme(self, settings_service):
        settings_service.update_theme("light")
        reloaded = SettingsService(settings_service._path)
        assert reloaded.settings.theme == "light"

    def test_save_currency(self, settings_service):
        settings_service.update_currency("USD")
        assert settings_service.settings.currency_code == "USD"
        assert settings_service.settings.currency_symbol == "$"
        assert formatters.get_currency_symbol() == "$"

    def test_save_ai_settings(self, settings_service):
        settings_service.update_ai_settings(
            gemini_api_key="gemini-test-key-1234",
            gemini_model="gemini-2.0-flash",
        )
        settings = settings_service.settings
        assert settings.gemini_api_key == "gemini-test-key-1234"
        assert settings.gemini_model == "gemini-2.0-flash"
        assert settings.masked_gemini_key().endswith("1234")

    def test_clear_gemini_key(self, settings_service):
        settings_service.update_ai_settings(
            gemini_api_key="gemini-test-key",
        )
        settings_service.update_ai_settings(
            clear_gemini_key=True,
        )
        assert settings_service.settings.gemini_api_key == ""

    def test_invalid_theme_rejected(self, settings_service):
        with pytest.raises(ValidationError):
            settings_service.save(AppSettings(theme="neon"))

    def test_backup_database(self, settings_service, db_paths):
        db_file, backups_dir = db_paths
        path = settings_service.backup_database()
        assert Path(path).exists()
        assert Path(path).read_bytes() == db_file.read_bytes()

    def test_backup_to_custom_path(self, settings_service, db_paths, tmp_path):
        dest = tmp_path / "custom_backup.db"
        path = settings_service.backup_database(str(dest))
        assert Path(path) == dest
        assert dest.exists()

    def test_restore_database(self, settings_service, db_paths, tmp_path):
        db_file, _ = db_paths
        backup = tmp_path / "restore_source.db"
        backup.write_bytes(b"restored-content")

        settings_service.restore_database(str(backup))
        assert db_file.read_bytes() == b"restored-content"

    def test_restore_invalid_file(self, settings_service, tmp_path):
        bad = tmp_path / "notadb.txt"
        bad.write_text("nope")
        with pytest.raises(ValidationError):
            settings_service.restore_database(str(bad))

    def test_persisted_json_structure(self, settings_service, settings_path):
        settings_service.update_theme("light")
        data = json.loads(settings_path.read_text())
        assert data["theme"] == "light"
        assert "currency_code" in data
        assert "gemini_api_key" in data
