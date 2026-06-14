"""
Goal repository for savings goal data access.

Encapsulates all database queries related to the Goal model.
"""

from typing import Optional, List

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.goal import Goal
from app.repositories.base_repository import BaseRepository


class GoalRepository(BaseRepository[Goal]):
    """Repository for Goal entity CRUD and search operations."""

    def __init__(self, session: Session) -> None:
        super().__init__(session, Goal)

    def search(self, query_text: str = "") -> List[Goal]:
        """Search goals by name (case-insensitive partial match)."""
        query = self._session.query(Goal)
        if query_text.strip():
            pattern = f"%{query_text.strip().lower()}%"
            query = query.filter(func.lower(Goal.name).like(pattern))
        return list(query.order_by(Goal.target_date, Goal.name).all())

    def create(
        self,
        name: str,
        target_amount,
        current_amount,
        target_date,
    ) -> Goal:
        """Create and persist a new savings goal."""
        goal = Goal(
            name=name.strip(),
            target_amount=target_amount,
            current_amount=current_amount,
            target_date=target_date,
        )
        return self.add(goal)
