"""
Application session management.

Tracks the currently authenticated user and persists Remember Me preferences.
"""

import json
import logging
from dataclasses import dataclass, asdict
from typing import Optional

from app.utils.paths import get_session_file_path

logger = logging.getLogger(__name__)


@dataclass
class AuthUser:
    """Lightweight authenticated user representation for the session layer."""

    id: int
    username: str
    email: str

    @property
    def initials(self) -> str:
        """Return up to two uppercase initials for avatar display."""
        parts = self.username.replace("_", " ").split()
        if len(parts) >= 2:
            return (parts[0][0] + parts[1][0]).upper()
        return self.username[:2].upper()


@dataclass
class SessionData:
    """Serializable session state stored on disk."""

    user_id: int
    username: str
    email: str
    remember_me: bool = False


class SessionManager:
    """
    Singleton session manager for the authenticated user.

    Handles in-memory session state and optional persistence for Remember Me.
    """

    _instance: Optional["SessionManager"] = None

    def __new__(cls) -> "SessionManager":
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self) -> None:
        if self._initialized:
            return
        self._current_user: Optional[AuthUser] = None
        self._remember_me: bool = False
        self._initialized = True

    @property
    def is_authenticated(self) -> bool:
        """Return True if a user is currently logged in."""
        return self._current_user is not None

    @property
    def current_user(self) -> Optional[AuthUser]:
        """Return the currently authenticated user, or None."""
        return self._current_user

    @property
    def remember_me(self) -> bool:
        """Return whether Remember Me is enabled for the current session."""
        return self._remember_me

    def login(self, user: AuthUser, remember_me: bool = False) -> None:
        """
        Establish an authenticated session for the given user.

        Args:
            user: The authenticated user data.
            remember_me: Persist session to disk when True.
        """
        self._current_user = user
        self._remember_me = remember_me

        if remember_me:
            self._save_session(user, remember_me=True)
        else:
            self._clear_persisted_session()

        logger.info("User '%s' logged in (remember_me=%s).", user.username, remember_me)

    def logout(self) -> None:
        """Clear the current session and remove persisted credentials."""
        if self._current_user:
            logger.info("User '%s' logged out.", self._current_user.username)
        self._current_user = None
        self._remember_me = False
        self._clear_persisted_session()

    def load_remembered_session(self) -> Optional[SessionData]:
        """
        Load a previously persisted session from disk.

        Returns:
            SessionData if a valid session file exists, else None.
        """
        session_path = get_session_file_path()
        if not session_path.exists():
            return None

        try:
            with open(session_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            session = SessionData(
                user_id=data["user_id"],
                username=data["username"],
                email=data["email"],
                remember_me=data.get("remember_me", False),
            )
            if not session.remember_me:
                return None
            return session
        except (json.JSONDecodeError, KeyError, TypeError) as exc:
            logger.warning("Invalid session file, clearing: %s", exc)
            self._clear_persisted_session()
            return None

    def get_remembered_username(self) -> str:
        """Return the username from a persisted session, or empty string."""
        session = self.load_remembered_session()
        return session.username if session else ""

    def _save_session(self, user: AuthUser, remember_me: bool) -> None:
        """Write session data to the session file."""
        session_path = get_session_file_path()
        data = SessionData(
            user_id=user.id,
            username=user.username,
            email=user.email,
            remember_me=remember_me,
        )
        try:
            with open(session_path, "w", encoding="utf-8") as f:
                json.dump(asdict(data), f, indent=2)
        except OSError as exc:
            logger.error("Failed to save session: %s", exc)

    def _clear_persisted_session(self) -> None:
        """Remove the persisted session file if it exists."""
        session_path = get_session_file_path()
        if session_path.exists():
            try:
                session_path.unlink()
            except OSError as exc:
                logger.error("Failed to clear session file: %s", exc)

    @classmethod
    def reset_for_testing(cls) -> None:
        """Reset the singleton instance (for unit tests only)."""
        cls._instance = None


def get_session_manager() -> SessionManager:
    """Return the global SessionManager singleton."""
    return SessionManager()
