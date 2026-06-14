"""
Budget management service.

Handles validation, progress tracking, and business logic for budgets.
"""

import logging
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal, InvalidOperation
from typing import List, Optional

from app.database.session import session_scope
from app.models.category import CategoryType
from app.repositories.budget_repository import BudgetRepository
from app.repositories.category_repository import CategoryRepository
from app.repositories.transaction_repository import TransactionRepository
from app.services.exceptions import (
    ValidationError,
    BudgetNotFoundError,
    DuplicateBudgetError,
    CategoryNotFoundError,
)

logger = logging.getLogger(__name__)

WARNING_THRESHOLD = 80.0
DANGER_THRESHOLD = 100.0


@dataclass
class BudgetData:
    """Budget with spending progress for the UI layer."""

    id: int
    category_id: int
    category_name: str
    amount: Decimal
    month: int
    year: int
    spent: Decimal
    remaining: Decimal
    progress_percentage: float
    status: str

    @property
    def period_label(self) -> str:
        """Return formatted month/year label."""
        return datetime(self.year, self.month, 1).strftime("%B %Y")

    @property
    def status_label(self) -> str:
        """Return human-readable status message."""
        if self.status == "danger":
            return "Budget exceeded!"
        if self.status == "warning":
            return "Approaching budget limit (80%+)"
        return "On track"

    @property
    def amount_display(self) -> str:
        from app.utils.formatters import format_currency
        return format_currency(self.amount)

    @property
    def spent_display(self) -> str:
        from app.utils.formatters import format_currency
        return format_currency(self.spent)

    @property
    def remaining_display(self) -> str:
        from app.utils.formatters import format_currency
        return format_currency(self.remaining)


class BudgetService:
    """
    Business logic for budget management and progress tracking.

    Computes spending from transactions and determines alert status.
    """

    def list_with_progress(
        self,
        user_id: int,
        month: int,
        year: int,
    ) -> List[BudgetData]:
        """Return all budgets for a period with spending progress."""
        with session_scope() as session:
            budget_repo = BudgetRepository(session)
            tx_repo = TransactionRepository(session)
            budgets = budget_repo.list_by_period(month, year)
            return [
                self._build_progress(b, tx_repo, user_id) for b in budgets
            ]

    def get_by_id(self, user_id: int, budget_id: int) -> BudgetData:
        """Retrieve a single budget with progress data."""
        with session_scope() as session:
            budget_repo = BudgetRepository(session)
            tx_repo = TransactionRepository(session)
            budget = budget_repo.get_by_id_with_category(budget_id)
            if budget is None:
                raise BudgetNotFoundError(f"Budget with ID {budget_id} not found.")
            return self._build_progress(budget, tx_repo, user_id)

    def create(
        self,
        user_id: int,
        category_id: int,
        amount: str,
        month: int,
        year: int,
    ) -> BudgetData:
        """
        Create a new monthly category budget.

        Raises:
            ValidationError: If fields are invalid.
            DuplicateBudgetError: If budget exists for category+period.
            CategoryNotFoundError: If category is not an expense category.
        """
        parsed_amount = self._validate_fields(amount, category_id, month, year)

        with session_scope() as session:
            cat_repo = CategoryRepository(session)
            category = cat_repo.get_by_id(category_id)
            if category is None:
                raise CategoryNotFoundError("Selected category does not exist.")
            if category.type != CategoryType.EXPENSE:
                raise ValidationError(
                    "Budgets can only be set for expense categories.",
                    {"category": "Select an expense category."},
                )

            budget_repo = BudgetRepository(session)
            if budget_repo.exists_for_period(category_id, month, year):
                raise DuplicateBudgetError(
                    f"A budget for '{category.name}' already exists in "
                    f"{datetime(year, month, 1).strftime('%B %Y')}."
                )

            budget = budget_repo.create(category_id, parsed_amount, month, year)
            budget = budget_repo.get_by_id_with_category(budget.id)
            tx_repo = TransactionRepository(session)

        logger.info("Budget created: id=%d category=%d", budget.id, category_id)
        return self._build_progress(budget, tx_repo, user_id)

    def update(
        self,
        user_id: int,
        budget_id: int,
        category_id: int,
        amount: str,
        month: int,
        year: int,
    ) -> BudgetData:
        """
        Update an existing budget.

        Raises:
            ValidationError: If fields are invalid.
            BudgetNotFoundError: If budget does not exist.
            DuplicateBudgetError: If another budget conflicts on category+period.
        """
        parsed_amount = self._validate_fields(amount, category_id, month, year)

        with session_scope() as session:
            budget_repo = BudgetRepository(session)
            budget = budget_repo.get_by_id_with_category(budget_id)
            if budget is None:
                raise BudgetNotFoundError(f"Budget with ID {budget_id} not found.")

            cat_repo = CategoryRepository(session)
            category = cat_repo.get_by_id(category_id)
            if category is None:
                raise CategoryNotFoundError("Selected category does not exist.")
            if category.type != CategoryType.EXPENSE:
                raise ValidationError(
                    "Budgets can only be set for expense categories.",
                    {"category": "Select an expense category."},
                )

            if budget_repo.exists_for_period(
                category_id, month, year, exclude_id=budget_id
            ):
                raise DuplicateBudgetError(
                    f"A budget for '{category.name}' already exists in "
                    f"{datetime(year, month, 1).strftime('%B %Y')}."
                )

            budget.category_id = category_id
            budget.limit_amount = parsed_amount
            budget.month = month
            budget.year = year
            budget_repo.update(budget)
            budget = budget_repo.get_by_id_with_category(budget_id)
            tx_repo = TransactionRepository(session)

        logger.info("Budget updated: id=%d", budget_id)
        return self._build_progress(budget, tx_repo, user_id)

    def delete(self, budget_id: int) -> str:
        """Delete a budget by ID."""
        with session_scope() as session:
            budget_repo = BudgetRepository(session)
            budget = budget_repo.get_by_id_with_category(budget_id)
            if budget is None:
                raise BudgetNotFoundError(f"Budget with ID {budget_id} not found.")
            name = budget.category.name if budget.category else "Budget"
            budget_repo.delete(budget)

        logger.info("Budget deleted: id=%d", budget_id)
        return f"Budget for '{name}' deleted successfully."

    def get_alerts(self, budgets: List[BudgetData]) -> List[str]:
        """Return alert messages for budgets in warning or danger status."""
        alerts = []
        for b in budgets:
            if b.status == "danger":
                alerts.append(
                    f"⚠ {b.category_name}: Budget exceeded! "
                    f"Spent {b.spent_display} of {b.amount_display}"
                )
            elif b.status == "warning":
                alerts.append(
                    f"⚡ {b.category_name}: {b.progress_percentage:.0f}% used — "
                    f"approaching budget limit"
                )
        return alerts

    def _validate_fields(
        self,
        amount: str,
        category_id: int,
        month: int,
        year: int,
    ) -> Decimal:
        """Validate budget fields and return parsed amount."""
        errors: dict[str, str] = {}
        parsed = self._parse_amount(amount, errors)

        if not category_id:
            errors["category"] = "Please select a category."
        if month < 1 or month > 12:
            errors["month"] = "Month must be between 1 and 12."
        if year < 2000 or year > 2100:
            errors["year"] = "Please enter a valid year."

        if errors:
            raise ValidationError("Please fix the errors below.", errors)
        return parsed

    @staticmethod
    def _parse_amount(amount: str, errors: dict[str, str]) -> Decimal:
        amount = amount.strip()
        if not amount:
            errors["amount"] = "Budget amount is required."
            return Decimal("0")
        try:
            value = Decimal(amount)
        except (InvalidOperation, ValueError):
            errors["amount"] = "Please enter a valid numeric amount."
            return Decimal("0")
        if value <= 0:
            errors["amount"] = "Amount must be greater than zero."
        return value.quantize(Decimal("0.01"))

    def _build_progress(self, budget, tx_repo, user_id: int) -> BudgetData:
        """Compute spending progress for a budget."""
        spent = tx_repo.get_category_expense(
            user_id, budget.category_id, budget.month, budget.year
        )
        amount = budget.limit_amount
        remaining = amount - spent
        progress = float(spent / amount * 100) if amount > 0 else 0.0
        status = self._compute_status(progress)

        return BudgetData(
            id=budget.id,
            category_id=budget.category_id,
            category_name=budget.category.name if budget.category else "—",
            amount=amount,
            month=budget.month,
            year=budget.year,
            spent=spent,
            remaining=remaining,
            progress_percentage=min(progress, 999.0),
            status=status,
        )

    @staticmethod
    def _compute_status(progress: float) -> str:
        if progress >= DANGER_THRESHOLD:
            return "danger"
        if progress >= WARNING_THRESHOLD:
            return "warning"
        return "ok"
