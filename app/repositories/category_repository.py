"""
Category repository for data access operations.

Encapsulates all database queries related to the Category model.
"""

from typing import Optional, List

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.category import Category, CategoryType
from app.models.transaction import Transaction
from app.repositories.base_repository import BaseRepository


class CategoryRepository(BaseRepository[Category]):
    """Repository for Category entity CRUD, search, and dependency checks."""

    def __init__(self, session: Session) -> None:
        super().__init__(session, Category)

    def get_by_name(
        self,
        name: str,
        *,
        exclude_id: Optional[int] = None,
    ) -> Optional[Category]:
        """Find a category by name (case-insensitive)."""
        query = (
            self._session.query(Category)
            .filter(func.lower(Category.name) == name.strip().lower())
        )
        if exclude_id is not None:
            query = query.filter(Category.id != exclude_id)
        return query.first()

    def name_exists(self, name: str, *, exclude_id: Optional[int] = None) -> bool:
        """Check whether a category name is already taken."""
        return self.get_by_name(name, exclude_id=exclude_id) is not None

    def search(
        self,
        query_text: str = "",
        *,
        category_type: Optional[CategoryType] = None,
    ) -> List[Category]:
        """
        Search categories by name with optional type filter.

        Args:
            query_text: Partial name match (case-insensitive).
            category_type: Filter to income or expense when provided.
        """
        query = self._session.query(Category)

        if query_text.strip():
            pattern = f"%{query_text.strip().lower()}%"
            query = query.filter(func.lower(Category.name).like(pattern))

        if category_type is not None:
            query = query.filter(Category.type == category_type)

        return list(query.order_by(Category.type, Category.name).all())

    def has_transactions(self, category_id: int) -> bool:
        """Return True if any transactions reference this category."""
        count = (
            self._session.query(func.count(Transaction.id))
            .filter(Transaction.category_id == category_id)
            .scalar()
        )
        return count > 0

    def create(self, name: str, category_type: CategoryType) -> Category:
        """Create and persist a new category."""
        category = Category(name=name.strip(), type=category_type)
        return self.add(category)
