"""
Savings goal management service.

Handles validation, progress tracking, and achievement detection.
"""

import logging
from dataclasses import dataclass, replace
from datetime import date
from decimal import Decimal, InvalidOperation
from typing import List, Optional

from app.database.session import session_scope
from app.repositories.goal_repository import GoalRepository
from app.services.exceptions import ValidationError, GoalNotFoundError

logger = logging.getLogger(__name__)


@dataclass
class GoalData:
    """Savings goal with progress data for the UI layer."""

    id: int
    name: str
    target_amount: Decimal
    current_amount: Decimal
    target_date: date
    progress_percentage: float
    remaining: Decimal
    is_completed: bool
    just_achieved: bool = False

    @property
    def target_date_display(self) -> str:
        return self.target_date.strftime("%d %b %Y")

    @property
    def target_display(self) -> str:
        from app.utils.formatters import format_currency
        return format_currency(self.target_amount)

    @property
    def current_display(self) -> str:
        from app.utils.formatters import format_currency
        return format_currency(self.current_amount)

    @property
    def remaining_display(self) -> str:
        from app.utils.formatters import format_currency
        return format_currency(self.remaining)

    @property
    def completion_label(self) -> str:
        return f"{self.progress_percentage:.0f}% Complete"


@dataclass
class GoalSaveResult:
    """Result of a goal create/update operation."""

    goal: GoalData
    achievement_message: str = ""


class GoalService:
    """
    Business logic for savings goal management.

    Tracks progress toward targets and detects goal completion.
    """

    def get_all(self, query: str = "") -> List[GoalData]:
        """Return all goals with progress, optionally filtered by name."""
        with session_scope() as session:
            repo = GoalRepository(session)
            return [self._to_data(g) for g in repo.search(query)]

    def get_by_id(self, goal_id: int) -> GoalData:
        """Retrieve a single goal by ID."""
        with session_scope() as session:
            repo = GoalRepository(session)
            goal = repo.get_by_id(goal_id)
            if goal is None:
                raise GoalNotFoundError(f"Goal with ID {goal_id} not found.")
            return self._to_data(goal)

    def create(
        self,
        name: str,
        target_amount: str,
        current_amount: str,
        target_date: date,
    ) -> GoalSaveResult:
        """
        Create a new savings goal.

        Raises:
            ValidationError: If fields are invalid.
        """
        parsed_target, parsed_current = self._validate_fields(
            name, target_amount, current_amount, target_date
        )

        with session_scope() as session:
            repo = GoalRepository(session)
            goal = repo.create(name, parsed_target, parsed_current, target_date)

        data = self._to_data(goal)
        achievement = ""
        if data.is_completed:
            achievement = self._achievement_message(data.name)

        logger.info("Goal created: id=%d name=%s", goal.id, name.strip())
        return GoalSaveResult(
            goal=replace(data, just_achieved=data.is_completed),
            achievement_message=achievement,
        )

    def update(
        self,
        goal_id: int,
        name: str,
        target_amount: str,
        current_amount: str,
        target_date: date,
    ) -> GoalSaveResult:
        """
        Update an existing savings goal.

        Raises:
            ValidationError: If fields are invalid.
            GoalNotFoundError: If goal does not exist.
        """
        parsed_target, parsed_current = self._validate_fields(
            name, target_amount, current_amount, target_date
        )

        with session_scope() as session:
            repo = GoalRepository(session)
            goal = repo.get_by_id(goal_id)
            if goal is None:
                raise GoalNotFoundError(f"Goal with ID {goal_id} not found.")

            was_completed = self._is_completed(goal.current_amount, goal.target_amount)

            goal.name = name.strip()
            goal.target_amount = parsed_target
            goal.current_amount = parsed_current
            goal.target_date = target_date
            repo.update(goal)

        data = self._to_data(goal)
        just_achieved = data.is_completed and not was_completed
        achievement = ""
        if just_achieved:
            achievement = self._achievement_message(data.name)

        logger.info("Goal updated: id=%d", goal_id)
        return GoalSaveResult(
            goal=replace(data, just_achieved=just_achieved),
            achievement_message=achievement,
        )

    def delete(self, goal_id: int) -> str:
        """Delete a savings goal by ID."""
        with session_scope() as session:
            repo = GoalRepository(session)
            goal = repo.get_by_id(goal_id)
            if goal is None:
                raise GoalNotFoundError(f"Goal with ID {goal_id} not found.")
            name = goal.name
            repo.delete(goal)

        logger.info("Goal deleted: id=%d name=%s", goal_id, name)
        return f"Goal '{name}' deleted successfully."

    def get_completed_goals(self, goals: List[GoalData]) -> List[GoalData]:
        """Return goals that have reached 100% completion."""
        return [g for g in goals if g.is_completed]

    @staticmethod
    def _achievement_message(name: str) -> str:
        return f"Congratulations! You've achieved your '{name}' savings goal!"

    def _validate_fields(
        self,
        name: str,
        target_amount: str,
        current_amount: str,
        target_date: date,
    ) -> tuple[Decimal, Decimal]:
        """Validate goal fields and return parsed amounts."""
        errors: dict[str, str] = {}

        name = name.strip()
        if not name:
            errors["name"] = "Goal name is required."
        elif len(name) > 150:
            errors["name"] = "Name must not exceed 150 characters."

        parsed_target = self._parse_amount(target_amount, "target_amount", errors, min_value=True)
        parsed_current = self._parse_amount(
            current_amount, "current_amount", errors, min_value=False
        )

        if target_date is None:
            errors["target_date"] = "Please select a target date."

        if errors:
            raise ValidationError("Please fix the errors below.", errors)

        return parsed_target, parsed_current

    @staticmethod
    def _parse_amount(
        value: str,
        field: str,
        errors: dict[str, str],
        *,
        min_value: bool,
    ) -> Decimal:
        value = value.strip()
        if not value:
            errors[field] = "Amount is required."
            return Decimal("0")
        try:
            amount = Decimal(value)
        except (InvalidOperation, ValueError):
            errors[field] = "Please enter a valid numeric amount."
            return Decimal("0")
        if min_value and amount <= 0:
            errors[field] = "Amount must be greater than zero."
        elif not min_value and amount < 0:
            errors[field] = "Amount cannot be negative."
        return amount.quantize(Decimal("0.01"))

    @staticmethod
    def _is_completed(current: Decimal, target: Decimal) -> bool:
        return target > 0 and current >= target

    def _to_data(self, goal) -> GoalData:
        """Convert ORM Goal to GoalData with progress metrics."""
        target = goal.target_amount
        current = goal.current_amount
        remaining = max(target - current, Decimal("0"))
        progress = 0.0
        if target > 0:
            progress = min(float(current / target) * 100, 100.0)

        return GoalData(
            id=goal.id,
            name=goal.name,
            target_amount=target,
            current_amount=current,
            target_date=goal.target_date,
            progress_percentage=progress,
            remaining=remaining,
            is_completed=self._is_completed(current, target),
        )
