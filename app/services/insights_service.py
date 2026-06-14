"""
Smart Insights Engine.

Automatically generates financial insights from local transaction and budget data.
"""

from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal
from typing import List, Optional

from app.database.session import session_scope
from app.models.transaction import TransactionType
from app.repositories.transaction_repository import TransactionRepository
from app.services.budget_service import BudgetService
from app.utils.constants import Colors
from app.utils.formatters import format_currency, format_percentage


@dataclass
class InsightData:
    """A single smart insight for dashboard display."""

    key: str
    title: str
    value: str
    detail: str
    icon: str
    accent_color: str
    trend: str = "neutral"
    trend_label: str = ""

    @property
    def has_data(self) -> bool:
        return self.value not in ("—", "N/A", "No data")


@dataclass
class InsightsSnapshot:
    """Complete set of dashboard insights for a user."""

    insights: List[InsightData]
    generated_at: datetime
    month_label: str

    def by_key(self) -> dict[str, InsightData]:
        return {insight.key: insight for insight in self.insights}


class InsightsService:
    """
    Smart Insights Engine.

    Generates automatic insights for top categories, spending growth,
    savings rate, and budget utilization.
    """

    def __init__(self, budget_service: Optional[BudgetService] = None) -> None:
        self._budget_service = budget_service or BudgetService()

    def generate(self, user_id: int, *, month: int | None = None, year: int | None = None) -> InsightsSnapshot:
        """Generate all smart insights for the given period."""
        now = datetime.now()
        month = month or now.month
        year = year or now.year
        prev_month, prev_year = self._previous_month(month, year)
        month_label = datetime(year, month, 1).strftime("%B %Y")

        with session_scope() as session:
            repo = TransactionRepository(session)
            current_expense = repo.get_total_by_type(
                user_id, TransactionType.EXPENSE, month=month, year=year
            )
            previous_expense = repo.get_total_by_type(
                user_id, TransactionType.EXPENSE, month=prev_month, year=prev_year
            )
            current_income = repo.get_total_by_type(
                user_id, TransactionType.INCOME, month=month, year=year
            )
            start, end = repo._month_date_range(year, month)
            transactions = repo.search(user_id, date_from=start, date_to=end)

        budgets = self._budget_service.list_with_progress(user_id, month, year)
        savings = current_income - current_expense
        savings_rate = (
            float(savings / current_income) * 100 if current_income > 0 else 0.0
        )

        insights = [
            self._top_expense_category(transactions, current_expense),
            self._monthly_spending_growth(
                current_expense, previous_expense, month_label, prev_month, prev_year
            ),
            self._savings_rate_insight(savings_rate, savings, current_income, month_label),
            self._budget_utilization(budgets, month_label),
        ]

        return InsightsSnapshot(
            insights=insights,
            generated_at=datetime.now(),
            month_label=month_label,
        )

    def _top_expense_category(
        self, transactions, total_expense: Decimal
    ) -> InsightData:
        """Identify the highest spending category for the period."""
        totals: dict[str, Decimal] = {}
        for tx in transactions:
            if tx.transaction_type != TransactionType.EXPENSE:
                continue
            name = tx.category.name if tx.category else "Unknown"
            totals[name] = totals.get(name, Decimal("0")) + tx.amount

        if not totals or total_expense <= 0:
            return InsightData(
                key="top_category",
                title="Top Expense Category",
                value="—",
                detail="Add expenses to see your top category.",
                icon="🏷",
                accent_color=Colors.WARNING,
            )

        top_name = max(totals, key=totals.get)
        top_amount = totals[top_name]
        share = float(top_amount / total_expense * 100)

        return InsightData(
            key="top_category",
            title="Top Expense Category",
            value=top_name,
            detail=f"{format_currency(top_amount)} · {share:.1f}% of spending",
            icon="🏷",
            accent_color=Colors.WARNING,
            trend="up",
            trend_label="Highest spend",
        )

    def _monthly_spending_growth(
        self,
        current: Decimal,
        previous: Decimal,
        month_label: str,
        prev_month: int,
        prev_year: int,
    ) -> InsightData:
        """Compare current month spending against the previous month."""
        prev_label = datetime(prev_year, prev_month, 1).strftime("%b %Y")

        if current == 0 and previous == 0:
            return InsightData(
                key="spending_growth",
                title="Monthly Spending Growth",
                value="0%",
                detail="No spending recorded for comparison.",
                icon="📈",
                accent_color=Colors.PRIMARY,
                trend="neutral",
                trend_label="No change",
            )

        if previous > 0:
            growth = float((current - previous) / previous * 100)
        else:
            growth = 100.0 if current > 0 else 0.0

        if growth > 0:
            trend, trend_label = "up", "Spending increased"
            accent = Colors.DANGER
        elif growth < 0:
            trend, trend_label = "down", "Spending decreased"
            accent = Colors.SUCCESS
        else:
            trend, trend_label = "neutral", "Unchanged"
            accent = Colors.PRIMARY

        sign = "+" if growth > 0 else ""
        return InsightData(
            key="spending_growth",
            title="Monthly Spending Growth",
            value=f"{sign}{growth:.1f}%",
            detail=(
                f"{format_currency(current)} in {month_label} vs "
                f"{format_currency(previous)} in {prev_label}"
            ),
            icon="📈",
            accent_color=accent,
            trend=trend,
            trend_label=trend_label,
        )

    def _savings_rate_insight(
        self,
        savings_rate: float,
        savings: Decimal,
        income: Decimal,
        month_label: str,
    ) -> InsightData:
        """Summarize the user's savings rate for the month."""
        if income <= 0:
            return InsightData(
                key="savings_rate",
                title="Savings Rate",
                value="N/A",
                detail="Record income to calculate your savings rate.",
                icon="🏦",
                accent_color=Colors.SUCCESS,
                trend="neutral",
                trend_label="No income",
            )

        if savings_rate >= 20:
            trend, trend_label, accent = "up", "Healthy savings", Colors.SUCCESS
        elif savings_rate >= 0:
            trend, trend_label, accent = "neutral", "Room to improve", Colors.WARNING
        else:
            trend, trend_label, accent = "down", "Spending exceeds income", Colors.DANGER

        return InsightData(
            key="savings_rate",
            title="Savings Rate",
            value=format_percentage(savings_rate),
            detail=(
                f"{format_currency(savings)} saved of "
                f"{format_currency(income)} income in {month_label}"
            ),
            icon="🏦",
            accent_color=accent,
            trend=trend,
            trend_label=trend_label,
        )

    def _budget_utilization(self, budgets, month_label: str) -> InsightData:
        """Summarize overall budget utilization for the month."""
        if not budgets:
            return InsightData(
                key="budget_utilization",
                title="Budget Utilization",
                value="—",
                detail="Create budgets to track utilization.",
                icon="◎",
                accent_color=Colors.PRIMARY,
                trend="neutral",
                trend_label="No budgets",
            )

        avg_util = sum(b.progress_percentage for b in budgets) / len(budgets)
        exceeded = sum(1 for b in budgets if b.status == "danger")
        warning = sum(1 for b in budgets if b.status == "warning")
        on_track = len(budgets) - exceeded - warning

        if exceeded > 0:
            accent, trend, trend_label = Colors.DANGER, "up", f"{exceeded} over budget"
        elif warning > 0:
            accent, trend, trend_label = Colors.WARNING, "up", f"{warning} near limit"
        else:
            accent, trend, trend_label = Colors.SUCCESS, "down", "All on track"

        detail_parts = [f"{on_track} on track"]
        if warning:
            detail_parts.append(f"{warning} warning")
        if exceeded:
            detail_parts.append(f"{exceeded} exceeded")

        return InsightData(
            key="budget_utilization",
            title="Budget Utilization",
            value=f"{avg_util:.0f}%",
            detail=f"{' · '.join(detail_parts)} · {month_label}",
            icon="◎",
            accent_color=accent,
            trend=trend,
            trend_label=trend_label,
        )

    @staticmethod
    def _previous_month(month: int, year: int) -> tuple[int, int]:
        if month == 1:
            return 12, year - 1
        return month - 1, year
