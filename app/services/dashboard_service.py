"""
Dashboard service.

Computes financial summary metrics for the dashboard view.
"""

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

from app.database.session import session_scope
from app.models.transaction import TransactionType
from app.repositories.transaction_repository import TransactionRepository


@dataclass
class DashboardMetrics:
    """Financial summary data displayed on the dashboard."""

    total_balance: Decimal
    monthly_income: Decimal
    monthly_expense: Decimal
    savings: Decimal
    savings_rate: float
    month_label: str

    @property
    def has_data(self) -> bool:
        """Return True if any financial activity exists."""
        return any([
            self.total_balance != 0,
            self.monthly_income != 0,
            self.monthly_expense != 0,
        ])


class DashboardService:
    """
    Business logic for dashboard financial summaries.

    Aggregates transaction data into display-ready metrics.
    """

    def get_metrics(self, user_id: int, *, month: int | None = None, year: int | None = None) -> DashboardMetrics:
        """
        Compute dashboard metrics for a user.

        Args:
            user_id: Authenticated user ID.
            month: Target month (defaults to current).
            year: Target year (defaults to current).

        Returns:
            DashboardMetrics with balance, income, expense, and savings.
        """
        now = datetime.now()
        month = month or now.month
        year = year or now.year

        with session_scope() as session:
            repo = TransactionRepository(session)
            total_balance = repo.get_total_balance(user_id)
            monthly_income = repo.get_total_by_type(
                user_id, TransactionType.INCOME, month=month, year=year
            )
            monthly_expense = repo.get_total_by_type(
                user_id, TransactionType.EXPENSE, month=month, year=year
            )

        savings = monthly_income - monthly_expense
        savings_rate = 0.0
        if monthly_income > 0:
            savings_rate = float(savings / monthly_income) * 100

        month_label = datetime(year, month, 1).strftime("%B %Y")

        return DashboardMetrics(
            total_balance=total_balance,
            monthly_income=monthly_income,
            monthly_expense=monthly_expense,
            savings=savings,
            savings_rate=savings_rate,
            month_label=month_label,
        )
