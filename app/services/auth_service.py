"""
Authentication service.

Handles user registration, login, logout, and password verification
using the repository pattern and bcrypt hashing.
"""

import logging
from dataclasses import dataclass
from typing import Optional

from app.database.session import session_scope
from app.repositories.user_repository import UserRepository
from app.services.exceptions import (
    AuthenticationError,
    UserAlreadyExistsError,
    ValidationError,
)
from app.services.session_manager import AuthUser, SessionManager, get_session_manager
from app.utils.password import hash_password, verify_password
from app.utils.validators import (
    validate_login_fields,
    validate_registration_fields,
)

logger = logging.getLogger(__name__)


@dataclass
class AuthResult:
    """Result object returned after successful authentication."""

    user: AuthUser
    message: str


class AuthService:
    """
    Business logic for user authentication.

    Coordinates validation, password hashing, database access,
    and session management.
    """

    def __init__(self, session_manager: Optional[SessionManager] = None) -> None:
        self._session_manager = session_manager or get_session_manager()

    @property
    def session_manager(self) -> SessionManager:
        """Return the session manager instance."""
        return self._session_manager

    def register(
        self,
        username: str,
        email: str,
        password: str,
        confirm_password: str,
    ) -> AuthResult:
        """
        Register a new user account.

        Args:
            username: Desired username.
            email: User email address.
            password: Plain-text password.
            confirm_password: Password confirmation.

        Returns:
            AuthResult with the created user.

        Raises:
            ValidationError: If form fields are invalid.
            UserAlreadyExistsError: If username or email is taken.
        """
        field_errors = validate_registration_fields(
            username, email, password, confirm_password
        )
        if field_errors:
            raise ValidationError("Please fix the errors below.", field_errors)

        with session_scope() as session:
            repo = UserRepository(session)

            if repo.username_exists(username):
                raise UserAlreadyExistsError(
                    f"Username '{username.strip()}' is already taken."
                )
            if repo.email_exists(email):
                raise UserAlreadyExistsError(
                    f"Email '{email.strip().lower()}' is already registered."
                )

            password_hash = hash_password(password)
            user = repo.create_user(username, email, password_hash)

        auth_user = AuthUser(id=user.id, username=user.username, email=user.email)
        logger.info("New user registered: %s", auth_user.username)
        return AuthResult(
            user=auth_user,
            message="Account created successfully! Please sign in.",
        )

    def login(
        self,
        username: str,
        password: str,
        remember_me: bool = False,
    ) -> AuthResult:
        """
        Authenticate a user and establish a session.

        Args:
            username: Account username.
            password: Plain-text password.
            remember_me: Persist session when True.

        Returns:
            AuthResult with the authenticated user.

        Raises:
            ValidationError: If required fields are empty.
            AuthenticationError: If credentials are invalid.
        """
        field_errors = validate_login_fields(username, password)
        if field_errors:
            raise ValidationError("Please fix the errors below.", field_errors)

        with session_scope() as session:
            repo = UserRepository(session)
            user = repo.get_by_username(username)

            if user is None or not verify_password(password, user.password_hash):
                raise AuthenticationError("Invalid username or password.")

            auth_user = AuthUser(id=user.id, username=user.username, email=user.email)

        self._session_manager.login(auth_user, remember_me=remember_me)
        return AuthResult(
            user=auth_user,
            message=f"Welcome back, {auth_user.username}!",
        )

    def logout(self) -> None:
        """End the current user session."""
        self._session_manager.logout()

    def try_auto_login(self) -> Optional[AuthResult]:
        """
        Attempt automatic login from a remembered session.

        Returns:
            AuthResult if auto-login succeeds, else None.
        """
        session_data = self._session_manager.load_remembered_session()
        if session_data is None:
            return None

        with session_scope() as session:
            repo = UserRepository(session)
            user = repo.get_by_id(session_data.user_id)

            if user is None or user.username != session_data.username:
                self._session_manager.logout()
                return None

            auth_user = AuthUser(id=user.id, username=user.username, email=user.email)

        self._session_manager.login(auth_user, remember_me=True)
        logger.info("Auto-login successful for user '%s'.", auth_user.username)
        return AuthResult(
            user=auth_user,
            message=f"Welcome back, {auth_user.username}!",
        )

    def get_current_user(self) -> Optional[AuthUser]:
        """Return the currently logged-in user, if any."""
        return self._session_manager.current_user
