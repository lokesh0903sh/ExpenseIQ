"""
User repository for authentication data access.

Encapsulates all database queries related to the User model.
"""

from typing import Optional

from sqlalchemy.orm import Session

from app.models.user import User
from app.repositories.base_repository import BaseRepository


class UserRepository(BaseRepository[User]):
    """Repository for User entity CRUD and lookup operations."""

    def __init__(self, session: Session) -> None:
        super().__init__(session, User)

    def get_by_username(self, username: str) -> Optional[User]:
        """Find a user by username (case-sensitive)."""
        return (
            self._session.query(User)
            .filter(User.username == username.strip())
            .first()
        )

    def get_by_email(self, email: str) -> Optional[User]:
        """Find a user by email address (case-insensitive)."""
        return (
            self._session.query(User)
            .filter(User.email == email.strip().lower())
            .first()
        )

    def username_exists(self, username: str) -> bool:
        """Check whether a username is already taken."""
        return self.get_by_username(username) is not None

    def email_exists(self, email: str) -> bool:
        """Check whether an email is already registered."""
        return self.get_by_email(email) is not None

    def create_user(
        self,
        username: str,
        email: str,
        password_hash: str,
    ) -> User:
        """Create and persist a new user account."""
        user = User(
            username=username.strip(),
            email=email.strip().lower(),
            password_hash=password_hash,
        )
        return self.add(user)
