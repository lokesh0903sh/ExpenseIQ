"""
Dashboard view.

Displays financial summary cards, chart placeholders, and quick insights
in a scrollable dark-themed layout with live data from DashboardService.
"""

from PySide2.QtWidgets import (
    QWidget, QVBoxLayout, QLabel, QGridLayout, QScrollArea, QFrame,
    QHBoxLayout,
)
from PySide2.QtCore import Qt

from app.services.dashboard_service import DashboardService, DashboardMetrics
from app.services.insights_service import InsightsService
from app.services.session_manager import AuthUser
from app.utils.constants import Colors
from app.utils.formatters import format_currency, format_percentage
from app.widgets.metric_card import MetricCard
from app.widgets.insight_card import InsightCard
from app.widgets.chart_placeholder import ChartPlaceholderCard
from app.widgets.section_header import SectionHeader


class DashboardView(QWidget):
    """
    Main dashboard screen with metric cards and chart placeholders.

    Loads live financial data via DashboardService and supports refresh.
    """

    def __init__(
        self,
        user: AuthUser,
        dashboard_service: DashboardService | None = None,
        insights_service: InsightsService | None = None,
        parent=None,
    ) -> None:
        super().__init__(parent)
        self._user = user
        self._dashboard_service = dashboard_service or DashboardService()
        self._insights_service = insights_service or InsightsService()
        self._metric_cards: dict[str, MetricCard] = {}
        self._insight_cards: dict[str, InsightCard] = {}
        self._setup_ui()
        self.refresh()

    def _setup_ui(self) -> None:
        """Build the scrollable dashboard layout."""
        outer_layout = QVBoxLayout(self)
        outer_layout.setContentsMargins(0, 0, 0, 0)
        outer_layout.setSpacing(0)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        scroll.setStyleSheet(f"""
            QScrollArea {{
                background-color: {Colors.BACKGROUND};
                border: none;
            }}
        """)

        container = QWidget()
        container.setStyleSheet(f"background-color: {Colors.BACKGROUND};")
        self._content_layout = QVBoxLayout(container)
        self._content_layout.setContentsMargins(32, 24, 32, 32)
        self._content_layout.setSpacing(28)

        self._content_layout.addWidget(self._create_header())
        self._content_layout.addLayout(self._create_metrics_grid())
        self._content_layout.addWidget(
            SectionHeader("Analytics Overview", "Visual insights into your spending patterns")
        )
        self._content_layout.addLayout(self._create_charts_row_primary())
        self._content_layout.addLayout(self._create_charts_row_secondary())
        self._content_layout.addWidget(
            SectionHeader("Smart Insights", "Automatic analysis of your spending patterns")
        )
        self._content_layout.addLayout(self._create_insights_row())
        self._content_layout.addStretch()

        scroll.setWidget(container)
        outer_layout.addWidget(scroll)

    def _create_header(self) -> QWidget:
        """Create personalized welcome header."""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(4)

        self._welcome_label = QLabel()
        self._welcome_label.setStyleSheet(f"""
            font-size: 28px;
            font-weight: 700;
            color: {Colors.TEXT};
        """)
        layout.addWidget(self._welcome_label)

        self._period_label = QLabel()
        self._period_label.setStyleSheet(f"color: {Colors.TEXT_MUTED}; font-size: 14px;")
        layout.addWidget(self._period_label)

        return widget

    def _create_metrics_grid(self) -> QGridLayout:
        """Create the four primary financial metric cards."""
        grid = QGridLayout()
        grid.setSpacing(16)

        card_defs = [
            ("balance", "Total Balance", "💰", Colors.PRIMARY, "Net funds available"),
            ("income", "Monthly Income", "📈", Colors.SUCCESS, "Earned this month"),
            ("expense", "Monthly Expense", "📉", Colors.DANGER, "Spent this month"),
            ("savings", "Savings", "🏦", Colors.WARNING, "Saved this month"),
        ]

        for index, (key, title, icon, color, subtitle) in enumerate(card_defs):
            card = MetricCard(title, "—", icon, subtitle=subtitle, accent_color=color)
            self._metric_cards[key] = card
            grid.addWidget(card, 0, index)
            grid.setColumnStretch(index, 1)

        return grid

    def _create_charts_row_primary(self) -> QGridLayout:
        """Create the primary chart placeholder row."""
        grid = QGridLayout()
        grid.setSpacing(16)

        charts = [
            ChartPlaceholderCard(
                "Expense Breakdown",
                "Category-wise spending distribution",
                "🥧",
                chart_type="pie",
            ),
            ChartPlaceholderCard(
                "Monthly Trends",
                "Income vs expense comparison by month",
                "📊",
                chart_type="bar",
            ),
            ChartPlaceholderCard(
                "Spending Growth",
                "Track how your spending changes over time",
                "📈",
                chart_type="line",
            ),
        ]

        for index, chart in enumerate(charts):
            grid.addWidget(chart, 0, index)
            grid.setColumnStretch(index, 1)

        return grid

    def _create_charts_row_secondary(self) -> QGridLayout:
        """Create the secondary chart placeholder row."""
        grid = QGridLayout()
        grid.setSpacing(16)

        charts = [
            ChartPlaceholderCard(
                "Category Analysis",
                "Compare spending across top categories",
                "▦",
                chart_type="bar",
            ),
            ChartPlaceholderCard(
                "Budget Usage",
                "Track progress against your monthly budgets",
                "◎",
                chart_type="pie",
            ),
        ]

        for index, chart in enumerate(charts):
            grid.addWidget(chart, 0, index)
            grid.setColumnStretch(index, 1)

        return grid

    def _create_insights_row(self) -> QGridLayout:
        """Create smart insight cards for automatic analysis."""
        grid = QGridLayout()
        grid.setSpacing(16)

        insight_defs = [
            "top_category",
            "spending_growth",
            "savings_rate",
            "budget_utilization",
        ]

        for index, key in enumerate(insight_defs):
            card = InsightCard()
            self._insight_cards[key] = card
            grid.addWidget(card, 0, index)
            grid.setColumnStretch(index, 1)

        return grid

    def refresh(self) -> None:
        """Reload dashboard metrics and smart insights from the service layer."""
        metrics = self._dashboard_service.get_metrics(self._user.id)
        snapshot = self._insights_service.generate(self._user.id)
        self._update_header(metrics)
        self._update_metric_cards(metrics)
        self._update_insight_cards(snapshot)

    def _update_header(self, metrics: DashboardMetrics) -> None:
        """Update welcome and period labels."""
        self._welcome_label.setText(f"Welcome back, {self._user.username}!")
        self._period_label.setText(
            f"Financial overview for {metrics.month_label}"
        )

    def _update_metric_cards(self, metrics: DashboardMetrics) -> None:
        """Populate metric cards with computed values."""
        self._metric_cards["balance"].update_metric(
            format_currency(metrics.total_balance),
            "All-time net balance",
        )
        self._metric_cards["income"].update_metric(
            format_currency(metrics.monthly_income),
            f"Earned in {metrics.month_label}",
        )
        self._metric_cards["expense"].update_metric(
            format_currency(metrics.monthly_expense),
            f"Spent in {metrics.month_label}",
        )

        savings_subtitle = (
            f"{format_percentage(metrics.savings_rate)} savings rate"
            if metrics.monthly_income > 0
            else "No income recorded this month"
        )
        savings_color_value = format_currency(metrics.savings)
        self._metric_cards["savings"].update_metric(savings_color_value, savings_subtitle)

    def _update_insight_cards(self, snapshot) -> None:
        """Populate smart insight cards with generated analysis."""
        insight_map = snapshot.by_key()
        for key, card in self._insight_cards.items():
            insight = insight_map.get(key)
            if insight:
                card.update_insight(insight)
