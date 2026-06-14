"""
Budget repository for data access operations.

Encapsulates all database queries related to the Budget model.
"""

from typing import Optional, List

from sqlalchemy.orm import Session, joinedload

from app.models.budget import Budget
from app.repositories.base_repository import BaseRepository


class BudgetRepository(BaseRepository[Budget]):
    """Repository for Budget entity CRUD and lookup operations."""

    def __init__(self, session: Session) -> None:
        super().__init__(session, Budget)

    def get_by_period(
        self,
        category_id: int,
        month: int,
        year: int,
        *,
        exclude_id: Optional[int] = None,
    ) -> Optional[Budget]:
        """Find a budget for a category in a specific month/year."""
        query = (
            self._session.query(Budget)
            .options(joinedload(Budget.category))
            .filter(
                Budget.category_id == category_id,
                Budget.month == month,
                Budget.year == year,
            )
        )
        if exclude_id is not None:
            query = query.filter(Budget.id != exclude_id)
        return query.first()

    def exists_for_period(
        self,
        category_id: int,
        month: int,
        year: int,
        *,
        exclude_id: Optional[int] = None,
    ) -> bool:
        """Check if a budget already exists for category + period."""
        return self.get_by_period(
            category_id, month, year, exclude_id=exclude_id
        ) is not None

    def get_by_id_with_category(self, budget_id: int) -> Optional[Budget]:
        """Retrieve a budget with its category relationship loaded."""
        return (
            self._session.query(Budget)
            .options(joinedload(Budget.category))
            .filter(Budget.id == budget_id)
            .first()
        )

    def list_by_period(self, month: int, year: int) -> List[Budget]:
        """Return all budgets for a given month and year."""
        return list(
            self._session.query(Budget)
            .options(joinedload(Budget.category))
            .filter(Budget.month == month, Budget.year == year)
            .order_by(Budget.category_id)
            .all()
        )

    def create(
        self,
        category_id: int,
        amount,
        month: int,
        year: int,
    ) -> Budget:
        """Create and persist a new budget."""
        budget = Budget(
            category_id=category_id,
            limit_amount=amount,
            month=month,
            year=year,
        )
        return self.add(budget)
