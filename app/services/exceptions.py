"""
Custom exceptions for the service layer.

Provides typed errors that the UI can catch and display to users.
"""


class ServiceError(Exception):
    """Base exception for all service-layer errors."""

    def __init__(self, message: str) -> None:
        self.message = message
        super().__init__(message)


class ValidationError(ServiceError):
    """Raised when input validation fails."""

    def __init__(self, message: str, field_errors: dict[str, str] | None = None) -> None:
        self.field_errors = field_errors or {}
        super().__init__(message)


class AuthenticationError(ServiceError):
    """Raised when login credentials are invalid."""


class UserAlreadyExistsError(ServiceError):
    """Raised when registering with an existing username or email."""


class CategoryNotFoundError(ServiceError):
    """Raised when a category ID does not exist."""


class DuplicateCategoryError(ServiceError):
    """Raised when a category name is already in use."""


class CategoryInUseError(ServiceError):
    """Raised when attempting to delete a category with linked transactions."""


class TransactionNotFoundError(ServiceError):
    """Raised when a transaction ID does not exist."""


class BudgetNotFoundError(ServiceError):
    """Raised when a budget ID does not exist."""


class DuplicateBudgetError(ServiceError):
    """Raised when a budget already exists for the same category and period."""


class GoalNotFoundError(ServiceError):
    """Raised when a savings goal ID does not exist."""


class AIConfigurationError(ServiceError):
    """Raised when AI provider credentials are missing or invalid."""


class AIRequestError(ServiceError):
    """Raised when the AI provider returns an error."""


class DatabaseError(ServiceError):
    """Raised when a database operation fails."""


class ConfigurationError(ServiceError):
    """Raised when application configuration is invalid."""


class MigrationError(ServiceError):
    """Raised when a database migration fails."""
