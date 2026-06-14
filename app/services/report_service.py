"""
Report data models and aggregation service (Model layer).

Builds structured report data using Pandas for export templates.
"""

from calendar import monthrange
from dataclasses import dataclass, field
from datetime import date, datetime
from enum import Enum
from typing import List, Optional

import pandas as pd

from app.database.session import session_scope
from app.repositories.transaction_repository import TransactionRepository
from app.services.analytics_service import AnalyticsService, AnalyticsFilter, ChartSeries
from app.services.session_manager import AuthUser


class ReportType(str, Enum):
    """Supported report types."""

    MONTHLY_EXPENSE = "monthly_expense"
    YEARLY_SUMMARY = "yearly_summary"
    CATEGORY_WISE = "category_wise"

    @property
    def label(self) -> str:
        labels = {
            ReportType.MONTHLY_EXPENSE: "Monthly Expense Report",
            ReportType.YEARLY_SUMMARY: "Yearly Summary",
            ReportType.CATEGORY_WISE: "Category Wise Report",
        }
        return labels[self]


@dataclass
class ReportSummaryCard:
    """Single summary metric for report cards."""

    title: str
    value: str
    accent: str = "#3B82F6"


@dataclass
class ReportData:
    """Complete report dataset for all export formats."""

    report_type: ReportType
    title: str
    period_label: str
    username: str
    generated_at: datetime
    total_income: float
    total_expense: float
    net_savings: float
    transaction_count: int
    transactions_df: pd.DataFrame
    category_df: pd.DataFrame
    monthly_expenses: ChartSeries
    category_breakdown: ChartSeries
    savings_trend: ChartSeries
    summary_cards: List[ReportSummaryCard] = field(default_factory=list)

    @property
    def has_data(self) -> bool:
        return self.transaction_count > 0


class ReportService:
    """
    Builds financial reports by aggregating transaction data.

    Delegates chart aggregation to AnalyticsService and formats
    report-specific DataFrames with Pandas.
    """

    def __init__(self, analytics_service: Optional[AnalyticsService] = None) -> None:
        self._analytics = analytics_service or AnalyticsService()

    def build_monthly_expense_report(
        self,
        user: AuthUser,
        month: int,
        year: int,
    ) -> ReportData:
        """Build a monthly expense report for the given period."""
        date_from = date(year, month, 1)
        date_to = date(year, month, monthrange(year, month)[1])
        filt = AnalyticsFilter(date_from=date_from, date_to=date_to)
        analytics = self._analytics.get_analytics(user.id, filt)

        tx_df = self._build_transactions_table(user.id, filt)
        cat_df = self._build_category_table(analytics.category_breakdown)

        period = datetime(year, month, 1).strftime("%B %Y")
        cards = self._build_summary_cards(analytics, extra_expense_focus=True)

        return ReportData(
            report_type=ReportType.MONTHLY_EXPENSE,
            title=ReportType.MONTHLY_EXPENSE.label,
            period_label=period,
            username=user.username,
            generated_at=datetime.now(),
            total_income=analytics.total_income,
            total_expense=analytics.total_expense,
            net_savings=analytics.net_savings,
            transaction_count=len(tx_df),
            transactions_df=tx_df,
            category_df=cat_df,
            monthly_expenses=analytics.monthly_expenses,
            category_breakdown=analytics.category_breakdown,
            savings_trend=analytics.savings_trend,
            summary_cards=cards,
        )

    def build_yearly_summary(
        self,
        user: AuthUser,
        year: int,
    ) -> ReportData:
        """Build a yearly financial summary report."""
        filt = AnalyticsFilter(date_from=date(year, 1, 1), date_to=date(year, 12, 31))
        analytics = self._analytics.get_analytics(user.id, filt)

        tx_df = self._build_transactions_table(user.id, filt)
        cat_df = self._build_category_table(analytics.category_breakdown)
        cards = self._build_summary_cards(analytics)

        return ReportData(
            report_type=ReportType.YEARLY_SUMMARY,
            title=ReportType.YEARLY_SUMMARY.label,
            period_label=str(year),
            username=user.username,
            generated_at=datetime.now(),
            total_income=analytics.total_income,
            total_expense=analytics.total_expense,
            net_savings=analytics.net_savings,
            transaction_count=len(tx_df),
            transactions_df=tx_df,
            category_df=cat_df,
            monthly_expenses=analytics.monthly_expenses,
            category_breakdown=analytics.category_breakdown,
            savings_trend=analytics.savings_trend,
            summary_cards=cards,
        )

    def build_category_report(
        self,
        user: AuthUser,
        date_from: date,
        date_to: date,
    ) -> ReportData:
        """Build a category-wise expense breakdown report."""
        filt = AnalyticsFilter(date_from=date_from, date_to=date_to)
        analytics = self._analytics.get_analytics(user.id, filt)

        tx_df = self._build_transactions_table(user.id, filt)
        cat_df = self._build_category_table(analytics.category_breakdown)
        cards = self._build_summary_cards(analytics, category_focus=True)

        period = f"{date_from.strftime('%d %b %Y')} — {date_to.strftime('%d %b %Y')}"

        return ReportData(
            report_type=ReportType.CATEGORY_WISE,
            title=ReportType.CATEGORY_WISE.label,
            period_label=period,
            username=user.username,
            generated_at=datetime.now(),
            total_income=analytics.total_income,
            total_expense=analytics.total_expense,
            net_savings=analytics.net_savings,
            transaction_count=len(tx_df),
            transactions_df=tx_df,
            category_df=cat_df,
            monthly_expenses=analytics.monthly_expenses,
            category_breakdown=analytics.category_breakdown,
            savings_trend=analytics.savings_trend,
            summary_cards=cards,
        )

    def _build_transactions_table(
        self,
        user_id: int,
        filt: AnalyticsFilter,
    ) -> pd.DataFrame:
        """Build a detailed transactions DataFrame for export."""
        with session_scope() as session:
            repo = TransactionRepository(session)
            transactions = repo.search(
                user_id,
                date_from=filt.date_from,
                date_to=filt.date_to,
            )

        if not transactions:
            return pd.DataFrame(columns=[
                "Date", "Type", "Category", "Description", "Amount"
            ])

        rows = [
            {
                "Date": t.transaction_date.strftime("%d %b %Y"),
                "Type": t.transaction_type.value.title(),
                "Category": t.category.name if t.category else "Unknown",
                "Description": t.description or "—",
                "Amount": f"₹{float(t.amount):,.2f}",
            }
            for t in transactions
        ]
        return pd.DataFrame(rows)

    def _build_category_table(self, series: ChartSeries) -> pd.DataFrame:
        """Build category breakdown table from chart series."""
        if not series.has_data:
            return pd.DataFrame(columns=["Category", "Amount", "Percentage"])

        total = sum(series.values)
        rows = []
        for label, value in zip(series.labels, series.values):
            pct = (value / total * 100) if total else 0
            rows.append({
                "Category": label,
                "Amount": f"₹{value:,.2f}",
                "Percentage": f"{pct:.1f}%",
            })
        return pd.DataFrame(rows)

    def _build_summary_cards(
        self,
        analytics,
        *,
        extra_expense_focus: bool = False,
        category_focus: bool = False,
    ) -> List[ReportSummaryCard]:
        """Build summary card data for report preview and PDF."""
        from app.utils.formatters import format_currency

        cards = [
            ReportSummaryCard(
                "Total Income",
                format_currency(analytics.total_income),
                "#22C55E",
            ),
            ReportSummaryCard(
                "Total Expenses",
                format_currency(analytics.total_expense),
                "#EF4444",
            ),
            ReportSummaryCard(
                "Net Savings",
                format_currency(analytics.net_savings),
                "#3B82F6",
            ),
        ]

        if extra_expense_focus and analytics.category_breakdown.has_data:
            top = analytics.category_breakdown.labels[0]
            top_val = analytics.category_breakdown.values[0]
            cards.append(ReportSummaryCard(
                "Top Category",
                f"{top} ({format_currency(top_val)})",
                "#F59E0B",
            ))
        elif category_focus and analytics.category_breakdown.has_data:
            cards.append(ReportSummaryCard(
                "Categories",
                str(len(analytics.category_breakdown.labels)),
                "#8B5CF6",
            ))
        else:
            savings_rate = 0.0
            if analytics.total_income > 0:
                savings_rate = analytics.net_savings / analytics.total_income * 100
            cards.append(ReportSummaryCard(
                "Savings Rate",
                f"{savings_rate:.1f}%",
                "#F59E0B",
            ))

        return cards
