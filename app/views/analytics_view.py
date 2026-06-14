"""
Analytics dashboard view (View layer).

Displays interactive charts with dynamic filtering and summary metrics.
"""

from datetime import date

from PySide2.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QComboBox, QLabel,
    QScrollArea, QFrame, QGridLayout, QDateEdit, QPushButton,
)
from PySide2.QtCore import Qt, QDate

from app.controllers.analytics_controller import AnalyticsController
from app.services.session_manager import AuthUser
from app.widgets.chart_panel import ChartPanel
from app.widgets.section_header import SectionHeader
from app.widgets.message_banner import MessageBanner
from app.utils.constants import Colors
from app.utils.formatters import format_currency


class AnalyticsView(QWidget):
    """
    Analytics dashboard with bar, pie, and line charts.

    Uses AnalyticsController (Controller) to load data from
    AnalyticsService (Model) and renders via ChartPanel widgets.
    """

    def __init__(
        self,
        user: AuthUser,
        controller: AnalyticsController | None = None,
        parent=None,
    ) -> None:
        super().__init__(parent)
        self._controller = controller or AnalyticsController(user)
        self._chart_panels: list[ChartPanel] = []
        self._setup_ui()
        self.refresh()

    def _setup_ui(self) -> None:
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setStyleSheet(f"QScrollArea {{ border: none; background: {Colors.BACKGROUND}; }}")

        container = QWidget()
        container.setStyleSheet(f"background-color: {Colors.BACKGROUND};")
        layout = QVBoxLayout(container)
        layout.setContentsMargins(32, 24, 32, 32)
        layout.setSpacing(20)

        layout.addWidget(SectionHeader(
            "Analytics",
            "Visualize spending patterns and savings trends",
        ))

        self._banner = MessageBanner()
        layout.addWidget(self._banner)

        layout.addLayout(self._create_filter_bar())
        layout.addLayout(self._create_summary_row())
        layout.addLayout(self._create_charts_grid())

        scroll.setWidget(container)
        outer.addWidget(scroll)

    def _create_filter_bar(self) -> QHBoxLayout:
        bar = QHBoxLayout()
        bar.setSpacing(12)

        bar.addWidget(self._filter_label("Period:"))
        self._preset_combo = QComboBox()
        self._preset_combo.addItem("Last 3 Months", 3)
        self._preset_combo.addItem("Last 6 Months", 6)
        self._preset_combo.addItem("Last 12 Months", 12)
        self._preset_combo.addItem("All Time", None)
        self._preset_combo.addItem("Custom Range", "custom")
        self._preset_combo.setCurrentIndex(1)
        self._preset_combo.setFixedHeight(40)
        self._preset_combo.setStyleSheet(self._combo_style())
        self._preset_combo.currentIndexChanged.connect(self._on_preset_changed)
        bar.addWidget(self._preset_combo)

        bar.addWidget(self._filter_label("From:"))
        self._date_from = QDateEdit()
        self._date_from.setCalendarPopup(True)
        self._date_from.setDate(QDate.currentDate().addMonths(-6))
        self._date_from.setDisplayFormat("dd MMM yyyy")
        self._date_from.setFixedHeight(40)
        self._date_from.setEnabled(False)
        self._date_from.setStyleSheet(self._combo_style())
        bar.addWidget(self._date_from)

        bar.addWidget(self._filter_label("To:"))
        self._date_to = QDateEdit()
        self._date_to.setCalendarPopup(True)
        self._date_to.setDate(QDate.currentDate())
        self._date_to.setDisplayFormat("dd MMM yyyy")
        self._date_to.setFixedHeight(40)
        self._date_to.setEnabled(False)
        self._date_to.setStyleSheet(self._combo_style())
        bar.addWidget(self._date_to)

        apply_btn = QPushButton("Apply")
        apply_btn.setFixedHeight(40)
        apply_btn.setEnabled(False)
        apply_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {Colors.PRIMARY};
                border: none;
                border-radius: 8px;
                color: {Colors.TEXT};
                font-weight: 600;
                padding: 0 16px;
            }}
            QPushButton:hover {{ background-color: {Colors.SIDEBAR_ACTIVE}; }}
            QPushButton:disabled {{ background-color: {Colors.BORDER}; }}
        """)
        apply_btn.clicked.connect(self._on_custom_apply)
        self._apply_btn = apply_btn
        bar.addWidget(apply_btn)

        bar.addStretch()
        return bar

    def _create_summary_row(self) -> QHBoxLayout:
        row = QHBoxLayout()
        row.setSpacing(16)

        self._income_label = self._summary_card("Total Income", "₹0.00", Colors.SUCCESS)
        self._expense_label = self._summary_card("Total Expenses", "₹0.00", Colors.DANGER)
        self._savings_label = self._summary_card("Net Savings", "₹0.00", Colors.PRIMARY)

        row.addWidget(self._income_label)
        row.addWidget(self._expense_label)
        row.addWidget(self._savings_label)
        return row

    def _create_charts_grid(self) -> QGridLayout:
        grid = QGridLayout()
        grid.setSpacing(16)

        self._expense_chart = ChartPanel()
        self._pie_chart = ChartPanel()
        self._savings_chart = ChartPanel()
        self._chart_panels = [
            self._expense_chart,
            self._pie_chart,
            self._savings_chart,
        ]

        for panel in self._chart_panels:
            panel.setStyleSheet(f"""
                ChartPanel, QWidget {{
                    background-color: {Colors.CARD};
                    border: 1px solid {Colors.BORDER};
                    border-radius: 14px;
                    padding: 12px;
                }}
            """)

        grid.addWidget(self._wrap_chart(self._expense_chart), 0, 0)
        grid.addWidget(self._wrap_chart(self._pie_chart), 0, 1)
        grid.addWidget(self._wrap_chart(self._savings_chart), 1, 0, 1, 2)

        return grid

    def _wrap_chart(self, panel: ChartPanel) -> QFrame:
        frame = QFrame()
        frame.setStyleSheet(f"""
            QFrame {{
                background-color: {Colors.CARD};
                border: 1px solid {Colors.BORDER};
                border-radius: 14px;
            }}
        """)
        fl = QVBoxLayout(frame)
        fl.setContentsMargins(12, 12, 12, 12)
        fl.addWidget(panel)
        return frame

    def refresh(self) -> None:
        """Reload analytics data and update all charts."""
        try:
            data = self._controller.refresh()
            self._update_summary(data)
            self._expense_chart.render(data.monthly_expenses)
            self._pie_chart.render(data.category_breakdown)
            self._savings_chart.render(data.savings_trend)
            self._banner.hide_message()
        except Exception:
            self._banner.show_error("Failed to load analytics data.")

    def _update_summary(self, data) -> None:
        self._set_summary_value(self._income_label, format_currency(data.total_income))
        self._set_summary_value(self._expense_label, format_currency(data.total_expense))
        self._set_summary_value(self._savings_label, format_currency(data.net_savings))

    def _on_preset_changed(self) -> None:
        preset = self._preset_combo.currentData()
        is_custom = preset == "custom"
        self._date_from.setEnabled(is_custom)
        self._date_to.setEnabled(is_custom)
        self._apply_btn.setEnabled(is_custom)

        if not is_custom:
            data = self._controller.set_preset_filter(preset)
            self._apply_data(data)

    def _on_custom_apply(self) -> None:
        qf = self._date_from.date()
        qt = self._date_to.date()
        date_from = date(qf.year(), qf.month(), qf.day())
        date_to = date(qt.year(), qt.month(), qt.day())
        data = self._controller.set_custom_filter(date_from, date_to)
        self._apply_data(data)

    def _apply_data(self, data) -> None:
        self._update_summary(data)
        self._expense_chart.render(data.monthly_expenses)
        self._pie_chart.render(data.category_breakdown)
        self._savings_chart.render(data.savings_trend)

    @staticmethod
    def _summary_card(title: str, value: str, color: str) -> QFrame:
        frame = QFrame()
        frame.setStyleSheet(f"""
            QFrame {{
                background-color: {Colors.CARD};
                border: 1px solid {Colors.BORDER};
                border-radius: 12px;
            }}
        """)
        layout = QVBoxLayout(frame)
        layout.setContentsMargins(16, 12, 16, 12)

        t = QLabel(title)
        t.setStyleSheet(f"color: {Colors.TEXT_MUTED}; font-size: 12px; font-weight: 600;")
        layout.addWidget(t)

        v = QLabel(value)
        v.setObjectName("value")
        v.setStyleSheet(f"color: {color}; font-size: 22px; font-weight: 800;")
        layout.addWidget(v)
        return frame

    @staticmethod
    def _set_summary_value(card: QFrame, value: str) -> None:
        label = card.findChild(QLabel, "value")
        if label:
            label.setText(value)

    @staticmethod
    def _filter_label(text: str) -> QLabel:
        label = QLabel(text)
        label.setStyleSheet(f"color: {Colors.TEXT_MUTED}; font-weight: 600;")
        return label

    @staticmethod
    def _combo_style() -> str:
        return f"""
            QComboBox, QDateEdit {{
                background-color: {Colors.CARD};
                border: 1px solid {Colors.BORDER};
                border-radius: 8px;
                padding: 8px 14px;
                color: {Colors.TEXT};
            }}
            QComboBox:focus, QDateEdit:focus {{ border-color: {Colors.PRIMARY}; }}
            QComboBox QAbstractItemView {{
                background-color: {Colors.CARD};
                color: {Colors.TEXT};
                selection-background-color: {Colors.PRIMARY};
            }}
        """
