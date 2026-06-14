"""Business logic layer (Service pattern)."""

from app.services.app_service import AppService
from app.services.auth_service import AuthService, AuthResult
from app.services.dashboard_service import DashboardService, DashboardMetrics
from app.services.category_service import CategoryService, CategoryData
from app.services.transaction_service import TransactionService, TransactionData
from app.services.budget_service import BudgetService, BudgetData
from app.services.goal_service import GoalService, GoalData, GoalSaveResult
from app.services.analytics_service import (
    AnalyticsService,
    AnalyticsFilter,
    AnalyticsData,
    ChartSeries,
)
from app.services.session_manager import SessionManager, AuthUser, get_session_manager
from app.services.report_service import ReportService, ReportData, ReportType, ReportSummaryCard
from app.services.notification_service import NotificationService, NotificationData
from app.services.ai_context_service import AIContextService, FinancialContext
from app.services.insights_service import InsightsService, InsightData, InsightsSnapshot
from app.services.settings_service import (
    SettingsService,
    AppSettings,
    AppTheme,
    get_settings_service,
    reset_settings_service_for_testing,
)

__all__ = [
    "AppService",
    "AuthService",
    "AuthResult",
    "DashboardService",
    "DashboardMetrics",
    "CategoryService",
    "CategoryData",
    "TransactionService",
    "TransactionData",
    "BudgetService",
    "BudgetData",
    "GoalService",
    "GoalData",
    "GoalSaveResult",
    "AnalyticsService",
    "AnalyticsFilter",
    "AnalyticsData",
    "ChartSeries",
    "SessionManager",
    "AuthUser",
    "get_session_manager",
    "ReportService",
    "ReportData",
    "ReportType",
    "ReportSummaryCard",
    "NotificationService",
    "NotificationData",
    "AIContextService",
    "FinancialContext",
    "AIAssistantService",
    "ChatMessageData",
    "ConversationData",
    "InsightsService",
    "InsightData",
    "InsightsSnapshot",
    "SettingsService",
    "AppSettings",
    "AppTheme",
    "get_settings_service",
    "reset_settings_service_for_testing",
]
