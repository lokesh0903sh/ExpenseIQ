"""View layer (MVC-like presentation components)."""

from app.views.base_window import BaseWindow
from app.views.main_window import MainWindow
from app.views.dashboard_view import DashboardView
from app.views.category_view import CategoryView
from app.views.category_dialog import CategoryDialog
from app.views.transaction_view import TransactionView
from app.views.transaction_dialog import TransactionDialog
from app.views.budget_view import BudgetView
from app.views.budget_dialog import BudgetDialog
from app.views.goal_view import GoalView
from app.views.goal_dialog import GoalDialog
from app.views.analytics_view import AnalyticsView
from app.views.reports_view import ReportsView
from app.views.ai_assistant_view import AIAssistantView
from app.views.settings_view import SettingsView
from app.views.notification_center_view import NotificationCenterView
from app.views.auth_window import AuthWindow
from app.views.login_view import LoginView
from app.views.register_view import RegisterView

__all__ = [
    "BaseWindow",
    "MainWindow",
    "DashboardView",
    "CategoryView",
    "CategoryDialog",
    "TransactionView",
    "TransactionDialog",
    "BudgetView",
    "BudgetDialog",
    "GoalView",
    "GoalDialog",
    "AnalyticsView",
    "AuthWindow",
    "LoginView",
    "RegisterView",
]
