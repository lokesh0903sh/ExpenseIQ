"""
Category management service.

Handles validation and business logic for category CRUD operations.
"""

import logging
from dataclasses import dataclass
from datetime import datetime
from typing import Optional, List

from app.database.session import session_scope
from app.models.category import CategoryType
from app.repositories.category_repository import CategoryRepository
from app.services.exceptions import (
    ValidationError,
    CategoryNotFoundError,
    DuplicateCategoryError,
    CategoryInUseError,
)

logger = logging.getLogger(__name__)


@dataclass
class CategoryData:
    """Lightweight category representation for the UI layer."""

    id: int
    name: str
    type: CategoryType
    created_at: datetime

    @property
    def type_label(self) -> str:
        """Return human-readable type label."""
        return "Income" if self.type == CategoryType.INCOME else "Expense"

    @property
    def created_at_display(self) -> str:
        """Return formatted created_at timestamp."""
        if self.created_at:
            return self.created_at.strftime("%d %b %Y")
        return "—"


class CategoryService:
    """
    Business logic for category management.

    Coordinates validation, duplicate checks, and repository access.
    """

    def get_all(self) -> List[CategoryData]:
        """Return all categories ordered by type and name."""
        with session_scope() as session:
            repo = CategoryRepository(session)
            return [self._to_data(c) for c in repo.search()]

    def search(
        self,
        query: str = "",
        *,
        category_type: Optional[CategoryType] = None,
    ) -> List[CategoryData]:
        """
        Search categories by name with optional type filter.

        Args:
            query: Partial name to match.
            category_type: Filter to Income or Expense when set.
        """
        with session_scope() as session:
            repo = CategoryRepository(session)
            categories = repo.search(query, category_type=category_type)
            return [self._to_data(c) for c in categories]

    def get_by_id(self, category_id: int) -> CategoryData:
        """Retrieve a single category by ID."""
        with session_scope() as session:
            repo = CategoryRepository(session)
            category = repo.get_by_id(category_id)
            if category is None:
                raise CategoryNotFoundError(f"Category with ID {category_id} not found.")
            return self._to_data(category)

    def create(self, name: str, category_type: CategoryType) -> CategoryData:
        """
        Create a new category.

        Raises:
            ValidationError: If name is invalid.
            DuplicateCategoryError: If name already exists.
        """
        self._validate_name(name)

        with session_scope() as session:
            repo = CategoryRepository(session)
            if repo.name_exists(name):
                raise DuplicateCategoryError(
                    f"Category '{name.strip()}' already exists."
                )
            category = repo.create(name, category_type)

        logger.info("Category created: %s (%s)", category.name, category.type.value)
        return self._to_data(category)

    def update(
        self,
        category_id: int,
        name: str,
        category_type: CategoryType,
    ) -> CategoryData:
        """
        Update an existing category.

        Raises:
            ValidationError: If name is invalid.
            CategoryNotFoundError: If category does not exist.
            DuplicateCategoryError: If new name conflicts with another category.
        """
        self._validate_name(name)

        with session_scope() as session:
            repo = CategoryRepository(session)
            category = repo.get_by_id(category_id)
            if category is None:
                raise CategoryNotFoundError(f"Category with ID {category_id} not found.")

            if repo.name_exists(name, exclude_id=category_id):
                raise DuplicateCategoryError(
                    f"Category '{name.strip()}' already exists."
                )

            category.name = name.strip()
            category.type = category_type
            repo.update(category)

        logger.info("Category updated: id=%d name=%s", category_id, name.strip())
        return self._to_data(category)

    def delete(self, category_id: int) -> str:
        """
        Delete a category by ID.

        Returns:
            Success message string.

        Raises:
            CategoryNotFoundError: If category does not exist.
            CategoryInUseError: If category has linked transactions.
        """
        with session_scope() as session:
            repo = CategoryRepository(session)
            category = repo.get_by_id(category_id)
            if category is None:
                raise CategoryNotFoundError(f"Category with ID {category_id} not found.")

            if repo.has_transactions(category_id):
                raise CategoryInUseError(
                    f"Cannot delete '{category.name}' — it has linked transactions."
                )

            name = category.name
            repo.delete(category)

        logger.info("Category deleted: id=%d name=%s", category_id, name)
        return f"Category '{name}' deleted successfully."

    @staticmethod
    def _validate_name(name: str) -> None:
        """Validate category name and raise ValidationError on failure."""
        name = name.strip()
        if not name:
            raise ValidationError("Category name is required.", {"name": "Name is required."})
        if len(name) > 100:
            raise ValidationError(
                "Category name must not exceed 100 characters.",
                {"name": "Name must not exceed 100 characters."},
            )

    @staticmethod
    def _to_data(category) -> CategoryData:
        """Convert ORM Category to CategoryData DTO."""
        return CategoryData(
            id=category.id,
            name=category.name,
            type=category.type,
            created_at=category.created_at,
        )
