"""Tests for authentication service and session management."""

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.database.base import Base
import app.models  # noqa: F401
from app.repositories.user_repository import UserRepository
from app.services.auth_service import AuthService
from app.services.session_manager import SessionManager
from app.services.exceptions import (
    AuthenticationError,
    UserAlreadyExistsError,
    ValidationError,
)
from app.utils.password import hash_password


@pytest.fixture
def db_engine():
    engine = create_engine("sqlite:///:memory:", future=True)
    Base.metadata.create_all(engine)
    yield engine
    engine.dispose()


@pytest.fixture
def session_manager():
    SessionManager.reset_for_testing()
    return SessionManager()


@pytest.fixture
def auth_service(db_engine, session_manager, monkeypatch):
    """AuthService with in-memory DB and fresh session manager."""
    from contextlib import contextmanager

    Session = sessionmaker(bind=db_engine)
    session = Session()

    @contextmanager
    def mock_session_scope():
        try:
            yield session
            session.commit()
        except Exception:
            session.rollback()
            raise

    monkeypatch.setattr("app.services.auth_service.session_scope", mock_session_scope)
    return AuthService(session_manager=session_manager)


class TestRegistration:
    def test_register_success(self, auth_service, db_engine):
        result = auth_service.register(
            "newuser", "new@example.com", "SecurePass1", "SecurePass1"
        )
        assert result.user.username == "newuser"
        assert result.user.email == "new@example.com"
        assert "successfully" in result.message.lower()

    def test_register_duplicate_username(self, auth_service, db_engine):
        auth_service.register(
            "dupuser", "first@example.com", "SecurePass1", "SecurePass1"
        )
        with pytest.raises(UserAlreadyExistsError):
            auth_service.register(
                "dupuser", "second@example.com", "SecurePass2", "SecurePass2"
            )

    def test_register_validation_error(self, auth_service):
        with pytest.raises(ValidationError) as exc_info:
            auth_service.register("", "bad", "short", "mismatch")
        assert len(exc_info.value.field_errors) > 0


class TestLogin:
    def test_login_success(self, auth_service):
        auth_service.register(
            "loginuser", "login@example.com", "SecurePass1", "SecurePass1"
        )
        result = auth_service.login("loginuser", "SecurePass1")
        assert result.user.username == "loginuser"
        assert auth_service.get_current_user() is not None

    def test_login_wrong_password(self, auth_service):
        auth_service.register(
            "loginuser2", "login2@example.com", "SecurePass1", "SecurePass1"
        )
        with pytest.raises(AuthenticationError):
            auth_service.login("loginuser2", "WrongPass1")

    def test_login_nonexistent_user(self, auth_service):
        with pytest.raises(AuthenticationError):
            auth_service.login("ghost", "SecurePass1")

    def test_remember_me_persists_session(self, auth_service, session_manager, tmp_path, monkeypatch):
        monkeypatch.setattr(
            "app.services.session_manager.get_session_file_path",
            lambda: tmp_path / "session.json",
        )
        auth_service.register(
            "rememberme", "rem@example.com", "SecurePass1", "SecurePass1"
        )
        auth_service.login("rememberme", "SecurePass1", remember_me=True)
        assert session_manager.remember_me is True
        assert (tmp_path / "session.json").exists()


class TestLogout:
    def test_logout_clears_session(self, auth_service, session_manager):
        auth_service.register(
            "logoutuser", "logout@example.com", "SecurePass1", "SecurePass1"
        )
        auth_service.login("logoutuser", "SecurePass1")
        assert auth_service.get_current_user() is not None
        auth_service.logout()
        assert auth_service.get_current_user() is None


class TestAutoLogin:
    def test_auto_login_with_valid_session(self, auth_service, session_manager, tmp_path, monkeypatch):
        monkeypatch.setattr(
            "app.services.session_manager.get_session_file_path",
            lambda: tmp_path / "session.json",
        )
        auth_service.register(
            "autouser", "auto@example.com", "SecurePass1", "SecurePass1"
        )
        auth_service.login("autouser", "SecurePass1", remember_me=True)

        # Simulate app restart: clear in-memory session, keep persisted file
        session_manager._current_user = None
        session_manager._remember_me = False

        result = auth_service.try_auto_login()
        assert result is not None
        assert result.user.username == "autouser"
