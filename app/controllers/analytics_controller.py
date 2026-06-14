"""
Analytics controller (Controller layer).

Coordinates filter changes, service calls, and view updates.
"""

from datetime import date

from app.services.analytics_service import (
    AnalyticsService,
    AnalyticsFilter,
    AnalyticsData,
)
from app.services.session_manager import AuthUser


class AnalyticsController:
    """
    MVC controller for the analytics dashboard.

    Bridges the AnalyticsService (Model) and AnalyticsView (View).
    """

    def __init__(
        self,
        user: AuthUser,
        service: AnalyticsService | None = None,
    ) -> None:
        self._user = user
        self._service = service or AnalyticsService()
        self._current_filter = AnalyticsFilter.last_n_months(6)

    @property
    def current_filter(self) -> AnalyticsFilter:
        return self._current_filter

    def set_preset_filter(self, months: int | None) -> AnalyticsData:
        """
        Apply a preset date-range filter.

        Args:
            months: Number of months back, or None for all time.
        """
        if months is None:
            self._current_filter = AnalyticsFilter.all_time()
        else:
            self._current_filter = AnalyticsFilter.last_n_months(months)
        return self.load_data()

    def set_custom_filter(self, date_from: date, date_to: date) -> AnalyticsData:
        """Apply a custom date-range filter."""
        self._current_filter = AnalyticsFilter(date_from=date_from, date_to=date_to)
        return self.load_data()

    def load_data(self) -> AnalyticsData:
        """Load analytics data using the current filter."""
        return self._service.get_analytics(self._user.id, self._current_filter)

    def refresh(self) -> AnalyticsData:
        """Reload analytics with the current filter (e.g. after new transactions)."""
        return self.load_data()
