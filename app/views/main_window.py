"""
Main application window.

Combines the sidebar, top bar, and a stacked view area for navigation
between application screens. Requires an authenticated user session.
"""

from PySide2.QtWidgets import QWidget, QHBoxLayout, QVBoxLayout, QStackedWidget
from PySide2.QtCore import Signal

from app.views.base_window import BaseWindow
from app.views.dashboard_view import DashboardView
from app.views.category_view import CategoryView
from app.views.transaction_view import TransactionView
from app.views.budget_view import BudgetView
from app.views.goal_view import GoalView
from app.views.analytics_view import AnalyticsView
from app.views.reports_view import ReportsView
from app.views.ai_assistant_view import AIAssistantView
from app.views.settings_view import SettingsView
from app.views.notification_center_view import NotificationCenterView
from app.views.placeholder_view import PlaceholderView, VIEW_TITLES
from app.widgets.sidebar import Sidebar
from app.widgets.top_bar import TopBar
from app.widgets.notification_popup import NotificationPopup
from app.widgets.notification_toast import NotificationToast
from app.services.auth_service import AuthService
from app.services.dashboard_service import DashboardService
from app.services.category_service import CategoryService
from app.services.transaction_service import TransactionService
from app.services.budget_service import BudgetService
from app.services.goal_service import GoalService
from app.controllers.analytics_controller import AnalyticsController
from app.controllers.notification_controller import NotificationController
from app.controllers.settings_controller import SettingsController
from app.services.session_manager import AuthUser
from app.utils.constants import AppConstants


class MainWindow(BaseWindow):
    """
    Primary application window with sidebar navigation.

    Manages view switching via a QStackedWidget and coordinates
    sidebar/top bar state updates.

    Signals:
        logout_requested: Emitted when the user initiates sign out.
    """

    logout_requested = Signal()

    def __init__(
        self,
        user: AuthUser,
        auth_service: AuthService,
        parent=None,
    ) -> None:
        self._user = user
        self._auth_service = auth_service
        self._dashboard_service = DashboardService()
        self._category_service = CategoryService()
        self._transaction_service = TransactionService()
        self._budget_service = BudgetService()
        self._goal_service = GoalService()
        self._notification_controller = NotificationController(user)
        self._settings_controller = SettingsController()
        self._notification_popup: NotificationPopup | None = None
        self._active_toasts: list[NotificationToast] = []
        super().__init__(parent)

    def _setup_ui(self) -> None:
        """Build the main window layout: sidebar + (top bar + content)."""
        central = QWidget()
        self.setCentralWidget(central)

        root_layout = QHBoxLayout(central)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)

        # Sidebar navigation
        self._sidebar = Sidebar()
        self._sidebar.navigation_changed.connect(self._on_navigation_changed)
        root_layout.addWidget(self._sidebar)

        # Right panel: top bar + stacked views
        right_panel = QWidget()
        right_layout = QVBoxLayout(right_panel)
        right_layout.setContentsMargins(0, 0, 0, 0)
        right_layout.setSpacing(0)

        self._top_bar = TopBar()
        self._top_bar.set_user(self._user)
        self._top_bar.logout_requested.connect(self.logout_requested.emit)
        self._top_bar.notifications_clicked.connect(self._toggle_notification_popup)
        right_layout.addWidget(self._top_bar)

        self._view_stack = QStackedWidget()
        self._views: dict[str, QWidget] = {}
        self._register_views()
        right_layout.addWidget(self._view_stack, stretch=1)

        root_layout.addWidget(right_panel, stretch=1)

        self._setup_notifications()

        # Show dashboard by default
        self._on_navigation_changed("dashboard")

    def _register_views(self) -> None:
        """Create and register all application views in the stacked widget."""
        # Dashboard with live metrics for the authenticated user
        self._dashboard_view = DashboardView(self._user, self._dashboard_service)
        self._add_view("dashboard", self._dashboard_view, "Dashboard")

        # Category management
        categories = CategoryView(self._category_service)
        self._add_view("categories", categories, "Categories")

        # Transaction management
        transactions = TransactionView(
            self._user,
            self._transaction_service,
            self._category_service,
        )
        transactions.data_changed.connect(self._dashboard_view.refresh)
        transactions.data_changed.connect(self._on_financial_data_changed)
        self._add_view("transactions", transactions, "Transactions")

        # Budget management
        self._budget_view = BudgetView(
            self._user,
            self._budget_service,
            self._category_service,
        )
        transactions.data_changed.connect(self._budget_view.refresh)
        self._add_view("budgets", self._budget_view, "Budgets")

        # Savings goals
        self._goal_view = GoalView(self._goal_service)
        self._goal_view.data_changed.connect(self._on_financial_data_changed)
        self._add_view("goals", self._goal_view, "Savings Goals")

        # Analytics dashboard
        self._analytics_controller = AnalyticsController(self._user)
        self._analytics_view = AnalyticsView(self._user, self._analytics_controller)
        transactions.data_changed.connect(self._analytics_view.refresh)
        self._add_view("analytics", self._analytics_view, "Analytics")

        # Reports module
        self._reports_view = ReportsView(self._user)
        transactions.data_changed.connect(self._reports_view.refresh)
        self._add_view("reports", self._reports_view, "Reports")

        # AI Assistant
        self._ai_assistant_view = AIAssistantView(self._user)
        transactions.data_changed.connect(self._ai_assistant_view.refresh)
        self._add_view("ai_assistant", self._ai_assistant_view, "AI Assistant")

        # Settings
        self._settings_view = SettingsView(self._settings_controller)
        self._settings_controller.data_restored.connect(self._refresh_all_views)
        self._settings_controller.settings_changed.connect(self._on_settings_changed)
        self._add_view("settings", self._settings_view, "Settings")

        # Notification center (accessed via top bar, not sidebar)
        self._notification_center_view = NotificationCenterView(
            self._user, self._notification_controller
        )
        self._add_view("notifications", self._notification_center_view, "Notifications")

        # Placeholder views for future phases
        for label, _icon_key, view_key in AppConstants.NAV_ITEMS:
            if view_key in (
                "dashboard", "categories", "transactions",
                "budgets", "goals", "analytics", "reports", "ai_assistant",
                "settings",
            ):
                continue
            title = VIEW_TITLES.get(view_key, label)
            placeholder = PlaceholderView(view_key)
            self._add_view(view_key, placeholder, title)

    def _setup_notifications(self) -> None:
        """Initialize notification controller wiring and startup checks."""
        self._notification_controller.unread_count_changed.connect(
            self._top_bar.set_unread_count
        )
        self._notification_controller.new_notifications.connect(
            self._show_notification_toasts
        )
        self._notification_controller.notifications_updated.connect(
            self._refresh_notification_popup
        )

        self._notification_controller.refresh()
        created = self._notification_controller.run_checks()
        if created:
            self._show_notification_toasts(created)

    def _toggle_notification_popup(self) -> None:
        """Show or hide the notification dropdown panel."""
        if self._notification_popup and self._notification_popup.isVisible():
            self._notification_popup.hide()
            return

        if self._notification_popup is None:
            self._notification_popup = NotificationPopup(self)
            self._notification_popup.notification_clicked.connect(
                self._on_popup_notification_clicked
            )
            self._notification_popup.view_all_clicked.connect(
                self._open_notification_center
            )
            self._notification_popup.mark_all_read_clicked.connect(
                self._mark_all_notifications_read
            )

        self._notification_popup.set_notifications(
            self._notification_controller.get_recent()
        )
        btn = self._top_bar.notification_button
        if btn:
            self._notification_popup.show_below(btn)

    def _refresh_notification_popup(self) -> None:
        """Update popup contents if currently visible."""
        if self._notification_popup and self._notification_popup.isVisible():
            self._notification_popup.set_notifications(
                self._notification_controller.get_recent()
            )

    def _on_popup_notification_clicked(self, notification_id: int) -> None:
        """Mark notification read and open the notification center."""
        self._notification_controller.mark_read(notification_id)
        if self._notification_popup:
            self._notification_popup.hide()
        self._open_notification_center()

    def _open_notification_center(self) -> None:
        """Navigate to the full notification history view."""
        self._notification_center_view.refresh()
        self._on_navigation_changed("notifications")

    def _mark_all_notifications_read(self) -> None:
        """Mark all notifications read from the popup."""
        self._notification_controller.mark_all_read()
        self._refresh_notification_popup()

    def _on_financial_data_changed(self) -> None:
        """Re-evaluate notification rules after data changes."""
        created = self._notification_controller.run_checks()
        if created:
            self._show_notification_toasts(created)

    def _show_notification_toasts(self, notifications: list) -> None:
        """Display toast popups for newly created notifications."""
        btn = self._top_bar.notification_button
        if not btn:
            return

        base_pos = btn.mapToGlobal(btn.rect().topRight())
        offset_y = 0
        for notification in notifications[:3]:
            toast = NotificationToast(notification, self)
            toast.clicked.connect(self._on_toast_clicked)
            toast.dismissed.connect(
                lambda t=toast: self._active_toasts.remove(t) if t in self._active_toasts else None
            )
            self._active_toasts.append(toast)
            toast.show_at(base_pos.x() - 360, base_pos.y() + offset_y)
            offset_y += 90

    def _on_toast_clicked(self, notification_id: int) -> None:
        """Handle toast click — mark read and open notification center."""
        self._notification_controller.mark_read(notification_id)
        self._open_notification_center()

    def _on_settings_changed(self) -> None:
        """Refresh views when currency or AI settings change."""
        self._dashboard_view.refresh()
        self._ai_assistant_view.refresh()

    def _refresh_all_views(self) -> None:
        """Refresh all data views after a database restore."""
        self._dashboard_view.refresh()
        self._budget_view.refresh()
        self._analytics_view.refresh()
        self._reports_view.refresh()
        self._ai_assistant_view.refresh()
        self._notification_controller.run_checks()

    def _add_view(self, view_key: str, widget: QWidget, title: str) -> None:
        """Register a view widget in the stacked widget."""
        self._views[view_key] = widget
        self._view_stack.addWidget(widget)
        widget.setProperty("page_title", title)

    def _on_navigation_changed(self, view_key: str) -> None:
        """
        Switch to the requested view and update navigation UI state.

        Args:
            view_key: Identifier of the view to display.
        """
        if view_key not in self._views:
            return

        if view_key != "notifications":
            self._sidebar.set_active_view(view_key)
        self._view_stack.setCurrentWidget(self._views[view_key])

        widget = self._views[view_key]
        title = widget.property("page_title") or view_key.replace("_", " ").title()
        self._top_bar.set_page_title(title)

        if view_key == "analytics" and hasattr(self, "_analytics_view"):
            self._analytics_view.refresh()
        if view_key == "ai_assistant" and hasattr(self, "_ai_assistant_view"):
            self._ai_assistant_view.refresh()
        if view_key == "settings" and hasattr(self, "_settings_view"):
            self._settings_view.refresh()
        if view_key == "notifications" and hasattr(self, "_notification_center_view"):
            self._notification_center_view.refresh()

    @property
    def current_user(self) -> AuthUser:
        """Return the authenticated user for this window session."""
        return self._user
