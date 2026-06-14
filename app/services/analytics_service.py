"""
Analytics service (Model layer).

Aggregates transaction data with Pandas for chart generation.
"""

from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from typing import List, Optional

import pandas as pd

from app.database.session import session_scope
from app.models.transaction import TransactionType
from app.repositories.transaction_repository import TransactionRepository


@dataclass
class AnalyticsFilter:
    """Filter parameters for analytics queries."""

    date_from: date
    date_to: date

    @classmethod
    def last_n_months(cls, months: int) -> "AnalyticsFilter":
        """Create a filter for the last N months from today."""
        today = date.today()
        start = today - timedelta(days=months * 30)
        return cls(date_from=start, date_to=today)

    @classmethod
    def all_time(cls) -> "AnalyticsFilter":
        """Create a filter spanning a wide date range."""
        return cls(date_from=date(2000, 1, 1), date_to=date.today())


@dataclass
class ChartSeries:
    """Chart-ready data series for the View layer."""

    title: str
    labels: List[str] = field(default_factory=list)
    values: List[float] = field(default_factory=list)
    chart_type: str = "bar"
    x_label: str = ""
    y_label: str = ""
    color: str = ""

    @property
    def has_data(self) -> bool:
        return bool(self.labels) and bool(self.values)


@dataclass
class AnalyticsData:
    """Complete analytics dataset for all charts."""

    monthly_expenses: ChartSeries
    category_breakdown: ChartSeries
    savings_trend: ChartSeries
    filter: AnalyticsFilter
    total_income: float = 0.0
    total_expense: float = 0.0
    net_savings: float = 0.0


class AnalyticsService:
    """
    Business logic for financial analytics and chart data preparation.

    Uses Pandas to aggregate transaction data into chart-ready series.
    """

    def get_analytics(
        self,
        user_id: int,
        analytics_filter: AnalyticsFilter,
    ) -> AnalyticsData:
        """
        Build analytics data for all charts within the given date filter.

        Args:
            user_id: Authenticated user ID.
            analytics_filter: Date range filter.

        Returns:
            AnalyticsData with three chart series and summary totals.
        """
        df = self._load_transactions(user_id, analytics_filter)

        monthly_expenses = self._build_monthly_expenses(df)
        category_breakdown = self._build_category_breakdown(df)
        savings_trend = self._build_savings_trend(df)

        total_income = 0.0
        total_expense = 0.0
        if not df.empty:
            total_income = float(df[df["type"] == "income"]["amount"].sum())
            total_expense = float(df[df["type"] == "expense"]["amount"].sum())

        return AnalyticsData(
            monthly_expenses=monthly_expenses,
            category_breakdown=category_breakdown,
            savings_trend=savings_trend,
            filter=analytics_filter,
            total_income=total_income,
            total_expense=total_expense,
            net_savings=total_income - total_expense,
        )

    def _load_transactions(
        self,
        user_id: int,
        analytics_filter: AnalyticsFilter,
    ) -> pd.DataFrame:
        """Load user transactions into a Pandas DataFrame."""
        with session_scope() as session:
            repo = TransactionRepository(session)
            transactions = repo.search(
                user_id,
                date_from=analytics_filter.date_from,
                date_to=analytics_filter.date_to,
            )

        if not transactions:
            return pd.DataFrame(columns=[
                "date", "amount", "type", "category", "period", "month_label"
            ])

        rows = [
            {
                "date": t.transaction_date,
                "amount": float(t.amount),
                "type": t.transaction_type.value,
                "category": t.category.name if t.category else "Unknown",
                "period": pd.Period(t.transaction_date, freq="M"),
                "month_label": t.transaction_date.strftime("%b %Y"),
            }
            for t in transactions
        ]
        return pd.DataFrame(rows)

    def _build_monthly_expenses(self, df: pd.DataFrame) -> ChartSeries:
        """Aggregate monthly expense totals for bar chart."""
        if df.empty:
            return ChartSeries(
                title="Monthly Expenses",
                chart_type="bar",
                x_label="Month",
                y_label="Amount (₹)",
                color="#EF4444",
            )

        expenses = df[df["type"] == "expense"]
        if expenses.empty:
            return ChartSeries(
                title="Monthly Expenses",
                chart_type="bar",
                x_label="Month",
                y_label="Amount (₹)",
                color="#EF4444",
            )

        grouped = (
            expenses.groupby("period", sort=True)["amount"]
            .sum()
            .reset_index()
        )
        grouped["label"] = grouped["period"].apply(
            lambda p: p.strftime("%b %Y")
        )

        return ChartSeries(
            title="Monthly Expenses",
            labels=grouped["label"].tolist(),
            values=grouped["amount"].round(2).tolist(),
            chart_type="bar",
            x_label="Month",
            y_label="Amount (₹)",
            color="#EF4444",
        )

    def _build_category_breakdown(self, df: pd.DataFrame) -> ChartSeries:
        """Aggregate expense totals by category for pie chart."""
        if df.empty:
            return ChartSeries(title="Expense Categories", chart_type="pie")

        expenses = df[df["type"] == "expense"]
        if expenses.empty:
            return ChartSeries(title="Expense Categories", chart_type="pie")

        grouped = (
            expenses.groupby("category", sort=False)["amount"]
            .sum()
            .sort_values(ascending=False)
            .reset_index()
        )

        return ChartSeries(
            title="Expense Categories",
            labels=grouped["category"].tolist(),
            values=grouped["amount"].round(2).tolist(),
            chart_type="pie",
        )

    def _build_savings_trend(self, df: pd.DataFrame) -> ChartSeries:
        """Compute monthly net savings (income - expense) for line chart."""
        if df.empty:
            return ChartSeries(
                title="Savings Trend",
                chart_type="line",
                x_label="Month",
                y_label="Savings (₹)",
                color="#22C55E",
            )

        income = (
            df[df["type"] == "income"]
            .groupby("period", sort=True)["amount"]
            .sum()
        )
        expense = (
            df[df["type"] == "expense"]
            .groupby("period", sort=True)["amount"]
            .sum()
        )

        all_periods = sorted(set(income.index) | set(expense.index))
        labels = []
        values = []
        for period in all_periods:
            inc = float(income.get(period, 0))
            exp = float(expense.get(period, 0))
            labels.append(period.strftime("%b %Y"))
            values.append(round(inc - exp, 2))

        return ChartSeries(
            title="Savings Trend",
            labels=labels,
            values=values,
            chart_type="line",
            x_label="Month",
            y_label="Savings (₹)",
            color="#22C55E",
        )
