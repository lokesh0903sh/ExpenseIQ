"""
AI context builder service.

Assembles local financial data into a structured context for the assistant.
"""

from dataclasses import dataclass
from datetime import date, datetime
from typing import List, Optional

from app.services.analytics_service import AnalyticsService, AnalyticsFilter
from app.services.dashboard_service import DashboardService
from app.services.budget_service import BudgetService
from app.services.goal_service import GoalService
from app.services.transaction_service import TransactionService
from app.services.session_manager import AuthUser
from app.utils.formatters import format_currency


@dataclass
class FinancialContext:
    """Structured financial snapshot for AI prompts."""

    username: str
    month_label: str
    total_balance: str
    monthly_income: str
    monthly_expense: str
    monthly_savings: str
    savings_rate: str
    top_category: str
    top_category_amount: str
    category_breakdown: List[str]
    monthly_trend: List[str]
    budgets: List[str]
    goals: List[str]
    recent_transactions: List[str]
    six_month_income: str
    six_month_expense: str
    six_month_savings: str

    def to_system_prompt(self) -> str:
        """Format context as a system prompt section."""
        lines = [
            f"You are ExpenseIQ AI, a personal finance assistant for {self.username}.",
            "Answer questions using ONLY the user's actual financial data below.",
            "Be concise, friendly, and actionable. Use ₹ for currency.",
            "If data is missing, say so honestly instead of guessing.",
            "",
            f"=== Current Month ({self.month_label}) ===",
            f"Balance: {self.total_balance}",
            f"Income: {self.monthly_income}",
            f"Expenses: {self.monthly_expense}",
            f"Savings: {self.monthly_savings} ({self.savings_rate} savings rate)",
            "",
            "=== Spending by Category (last 6 months) ===",
        ]
        if self.category_breakdown:
            lines.extend(f"  • {item}" for item in self.category_breakdown)
        else:
            lines.append("  No expense data available.")

        lines.extend([
            "",
            f"Highest spending category: {self.top_category} ({self.top_category_amount})",
            "",
            "=== Monthly Expense Trend ===",
        ])
        if self.monthly_trend:
            lines.extend(f"  • {item}" for item in self.monthly_trend)
        else:
            lines.append("  No trend data available.")

        lines.extend([
            "",
            "=== 6-Month Summary ===",
            f"Income: {self.six_month_income} | Expenses: {self.six_month_expense} | "
            f"Savings: {self.six_month_savings}",
            "",
            "=== Active Budgets (current month) ===",
        ])
        if self.budgets:
            lines.extend(f"  • {item}" for item in self.budgets)
        else:
            lines.append("  No budgets set.")

        lines.extend(["", "=== Savings Goals ==="])
        if self.goals:
            lines.extend(f"  • {item}" for item in self.goals)
        else:
            lines.append("  No savings goals.")

        lines.extend(["", "=== Recent Transactions ==="])
        if self.recent_transactions:
            lines.extend(f"  • {item}" for item in self.recent_transactions)
        else:
            lines.append("  No recent transactions.")

        return "\n".join(lines)


class AIContextService:
    """
    Builds personalized financial context from local ExpenseIQ data.

    Aggregates dashboard, analytics, budgets, goals, and transactions.
    """

    def __init__(
        self,
        dashboard_service: Optional[DashboardService] = None,
        analytics_service: Optional[AnalyticsService] = None,
        budget_service: Optional[BudgetService] = None,
        goal_service: Optional[GoalService] = None,
        transaction_service: Optional[TransactionService] = None,
    ) -> None:
        self._dashboard = dashboard_service or DashboardService()
        self._analytics = analytics_service or AnalyticsService()
        self._budgets = budget_service or BudgetService()
        self._goals = goal_service or GoalService()
        self._transactions = transaction_service or TransactionService()

    def build_context(self, user: AuthUser) -> FinancialContext:
        """Assemble a complete financial context snapshot for the user."""
        now = datetime.now()
        metrics = self._dashboard.get_metrics(user.id, month=now.month, year=now.year)
        analytics = self._analytics.get_analytics(
            user.id, AnalyticsFilter.last_n_months(6)
        )
        budgets = self._budgets.list_with_progress(user.id, now.month, now.year)
        goals = self._goals.get_all()
        transactions = self._transactions.search(
            user.id,
            date_from=date(now.year, now.month, 1),
            date_to=date.today(),
        )

        category_breakdown = []
        top_category = "N/A"
        top_amount = "₹0.00"
        if analytics.category_breakdown.has_data:
            total = sum(analytics.category_breakdown.values)
            for label, value in zip(
                analytics.category_breakdown.labels,
                analytics.category_breakdown.values,
            ):
                pct = (value / total * 100) if total else 0
                category_breakdown.append(
                    f"{label}: {format_currency(value)} ({pct:.1f}%)"
                )
            top_category = analytics.category_breakdown.labels[0]
            top_amount = format_currency(analytics.category_breakdown.values[0])

        monthly_trend = []
        if analytics.monthly_expenses.has_data:
            for label, value in zip(
                analytics.monthly_expenses.labels,
                analytics.monthly_expenses.values,
            ):
                monthly_trend.append(f"{label}: {format_currency(value)}")

        budget_lines = [
            (
                f"{b.category_name}: {b.spent_display} / {b.amount_display} "
                f"({b.progress_percentage:.0f}% — {b.status_label})"
            )
            for b in budgets
        ]

        goal_lines = [
            (
                f"{g.name}: {g.current_display} / {g.target_display} "
                f"({g.completion_label})"
            )
            for g in goals
        ]

        recent = sorted(
            transactions,
            key=lambda t: t.transaction_date,
            reverse=True,
        )[:8]
        recent_lines = [
            (
                f"{t.transaction_date.strftime('%d %b')}: {t.category_name} "
                f"— {t.type_label} {t.amount_display}"
                + (f" ({t.description})" if t.description else "")
            )
            for t in recent
        ]

        savings_rate = (
            f"{metrics.savings_rate:.1f}%"
            if metrics.monthly_income > 0
            else "N/A"
        )

        return FinancialContext(
            username=user.username,
            month_label=metrics.month_label,
            total_balance=format_currency(metrics.total_balance),
            monthly_income=format_currency(metrics.monthly_income),
            monthly_expense=format_currency(metrics.monthly_expense),
            monthly_savings=format_currency(metrics.savings),
            savings_rate=savings_rate,
            top_category=top_category,
            top_category_amount=top_amount,
            category_breakdown=category_breakdown,
            monthly_trend=monthly_trend,
            budgets=budget_lines,
            goals=goal_lines,
            recent_transactions=recent_lines,
            six_month_income=format_currency(analytics.total_income),
            six_month_expense=format_currency(analytics.total_expense),
            six_month_savings=format_currency(analytics.net_savings),
        )
