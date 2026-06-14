"""
Reports module view (View layer).

Provides report selection, preview summary cards, and multi-format export.
"""

from datetime import date

from PySide2.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QComboBox, QSpinBox, QLabel,
    QPushButton, QDateEdit, QGridLayout, QFrame, QFileDialog, QScrollArea,
)
from PySide2.QtCore import Qt, QDate

from app.controllers.reports_controller import ReportsController, ExportFormat
from app.services.report_service import ReportType, ReportSummaryCard
from app.services.session_manager import AuthUser
from app.services.exceptions import ValidationError
from app.widgets.section_header import SectionHeader
from app.widgets.message_banner import MessageBanner
from app.utils.constants import Colors


class ReportsView(QWidget):
    """
    Reports screen for previewing and exporting financial reports.

    Uses ReportsController to build data and export PDF, Excel, or CSV.
    """

    def __init__(
        self,
        user: AuthUser,
        controller: ReportsController | None = None,
        parent=None,
    ) -> None:
        super().__init__(parent)
        self._user = user
        self._controller = controller or ReportsController(user)
        self._summary_cards: list[QFrame] = []
        self._setup_ui()
        self._preview_report()

    def _setup_ui(self) -> None:
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setStyleSheet(f"border: none; background: {Colors.BACKGROUND};")

        container = QWidget()
        container.setStyleSheet(f"background: {Colors.BACKGROUND};")
        layout = QVBoxLayout(container)
        layout.setContentsMargins(32, 24, 32, 32)
        layout.setSpacing(20)

        layout.addWidget(SectionHeader(
            "Reports",
            "Generate and export professional financial reports",
        ))

        self._banner = MessageBanner()
        layout.addWidget(self._banner)

        layout.addWidget(self._build_config_card())
        layout.addWidget(self._build_preview_card())
        layout.addLayout(self._build_export_bar())

        scroll.setWidget(container)
        outer.addWidget(scroll)

    def _build_config_card(self) -> QFrame:
        frame = QFrame()
        frame.setStyleSheet(self._card_style())
        fl = QVBoxLayout(frame)
        fl.setContentsMargins(20, 16, 20, 16)
        fl.setSpacing(12)

        title = QLabel("Report Configuration")
        title.setStyleSheet(f"color: {Colors.TEXT}; font-size: 15px; font-weight: 700;")
        fl.addWidget(title)

        row1 = QHBoxLayout()
        row1.addWidget(self._label("Report Type:"))
        self._type_combo = QComboBox()
        for rt in ReportType:
            self._type_combo.addItem(rt.label, rt)
        self._type_combo.setFixedHeight(40)
        self._type_combo.setStyleSheet(self._input_style())
        self._type_combo.currentIndexChanged.connect(self._on_type_changed)
        row1.addWidget(self._type_combo, stretch=1)
        fl.addLayout(row1)

        self._period_widget = QWidget()
        self._period_layout = QHBoxLayout(self._period_widget)
        self._period_layout.setContentsMargins(0, 0, 0, 0)
        fl.addWidget(self._period_widget)

        self._month_spin = QSpinBox()
        self._month_spin.setRange(1, 12)
        self._month_spin.setValue(date.today().month)
        self._year_spin = QSpinBox()
        self._year_spin.setRange(2000, 2100)
        self._year_spin.setValue(date.today().year)
        self._date_from = QDateEdit()
        self._date_from.setCalendarPopup(True)
        self._date_from.setDate(QDate.currentDate().addMonths(-3))
        self._date_to = QDateEdit()
        self._date_to.setCalendarPopup(True)
        self._date_to.setDate(QDate.currentDate())

        for w in (self._month_spin, self._year_spin, self._date_from, self._date_to):
            w.setFixedHeight(40)
            w.setStyleSheet(self._input_style())

        preview_btn = QPushButton("Preview Report")
        preview_btn.setFixedHeight(40)
        preview_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {Colors.PRIMARY};
                border: none;
                border-radius: 8px;
                color: {Colors.TEXT};
                font-weight: 600;
                padding: 0 20px;
            }}
            QPushButton:hover {{ background-color: {Colors.SIDEBAR_ACTIVE}; }}
        """)
        preview_btn.clicked.connect(self._preview_report)
        fl.addWidget(preview_btn, alignment=Qt.AlignRight)

        self._rebuild_period_filters()
        return frame

    def _build_preview_card(self) -> QFrame:
        self._preview_frame = QFrame()
        self._preview_frame.setStyleSheet(self._card_style())
        pl = QVBoxLayout(self._preview_frame)
        pl.setContentsMargins(20, 16, 20, 16)
        pl.setSpacing(12)

        header = QLabel("Report Preview")
        header.setStyleSheet(f"color: {Colors.TEXT}; font-size: 15px; font-weight: 700;")
        pl.addWidget(header)

        self._preview_meta = QLabel()
        self._preview_meta.setStyleSheet(f"color: {Colors.TEXT_MUTED}; font-size: 13px;")
        pl.addWidget(self._preview_meta)

        self._cards_grid = QGridLayout()
        self._cards_grid.setSpacing(12)
        pl.addLayout(self._cards_grid)

        self._empty_preview = QLabel("Select a report type and click Preview Report.")
        self._empty_preview.setStyleSheet(f"color: {Colors.TEXT_MUTED}; padding: 24px;")
        self._empty_preview.setAlignment(Qt.AlignCenter)
        pl.addWidget(self._empty_preview)

        return self._preview_frame

    def _build_export_bar(self) -> QHBoxLayout:
        bar = QHBoxLayout()
        bar.setSpacing(12)

        bar.addWidget(self._label("Export Format:"))
        self._format_combo = QComboBox()
        for fmt in ExportFormat:
            self._format_combo.addItem(fmt.label, fmt)
        self._format_combo.setFixedHeight(40)
        self._format_combo.setStyleSheet(self._input_style())
        bar.addWidget(self._format_combo)

        bar.addStretch()

        export_btn = QPushButton("Export Report")
        export_btn.setObjectName("primaryButton")
        export_btn.setFixedHeight(44)
        export_btn.setStyleSheet(f"""
            QPushButton#primaryButton {{
                background-color: {Colors.SUCCESS};
                border: none;
                border-radius: 8px;
                color: {Colors.TEXT};
                font-weight: 700;
                font-size: 14px;
                padding: 0 28px;
            }}
            QPushButton#primaryButton:hover {{
                background-color: #16A34A;
            }}
        """)
        export_btn.clicked.connect(self._export_report)
        bar.addWidget(export_btn)
        return bar

    def _on_type_changed(self) -> None:
        self._rebuild_period_filters()

    def _rebuild_period_filters(self) -> None:
        while self._period_layout.count():
            item = self._period_layout.takeAt(0)
            if item.widget():
                item.widget().setParent(None)

        report_type = self._type_combo.currentData()

        if report_type == ReportType.MONTHLY_EXPENSE:
            self._period_layout.addWidget(self._label("Month:"))
            self._period_layout.addWidget(self._month_spin)
            self._period_layout.addWidget(self._label("Year:"))
            self._period_layout.addWidget(self._year_spin)
        elif report_type == ReportType.YEARLY_SUMMARY:
            self._period_layout.addWidget(self._label("Year:"))
            self._period_layout.addWidget(self._year_spin)
        else:
            self._period_layout.addWidget(self._label("From:"))
            self._period_layout.addWidget(self._date_from)
            self._period_layout.addWidget(self._label("To:"))
            self._period_layout.addWidget(self._date_to)

        self._period_layout.addStretch()

    def refresh(self) -> None:
        """Reload the current report preview after underlying data changes."""
        self._preview_report()

    def _preview_report(self) -> None:
        try:
            report = self._build_current_report()
            self._update_preview(report)
            self._banner.hide_message()
        except ValidationError as exc:
            self._banner.show_error(exc.message)
        except Exception:
            self._banner.show_error("Failed to generate report preview.")

    def _build_current_report(self):
        report_type = self._type_combo.currentData()
        if report_type == ReportType.MONTHLY_EXPENSE:
            return self._controller.preview_monthly(
                self._month_spin.value(), self._year_spin.value()
            )
        if report_type == ReportType.YEARLY_SUMMARY:
            return self._controller.preview_yearly(self._year_spin.value())
        qf = self._date_from.date()
        qt = self._date_to.date()
        return self._controller.preview_category(
            date(qf.year(), qf.month(), qf.day()),
            date(qt.year(), qt.month(), qt.day()),
        )

    def _update_preview(self, report) -> None:
        self._preview_meta.setText(
            f"{report.title}  •  {report.period_label}  •  "
            f"{report.transaction_count} transactions"
        )
        self._empty_preview.setVisible(not report.has_data)

        while self._cards_grid.count():
            item = self._cards_grid.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        for i, card in enumerate(report.summary_cards):
            widget = self._make_summary_card(card)
            row, col = divmod(i, 2)
            self._cards_grid.addWidget(widget, row, col)

    def _export_report(self) -> None:
        try:
            report = self._controller.last_report or self._build_current_report()
            if not report.has_data:
                self._banner.show_error("No data available to export for this period.")
                return

            fmt = self._format_combo.currentData()
            default_name = self._controller.default_filename(report, fmt)

            filter_str = {
                ExportFormat.PDF: "PDF Files (*.pdf)",
                ExportFormat.EXCEL: "Excel Files (*.xlsx)",
                ExportFormat.CSV: "CSV Files (*.csv)",
            }[fmt]

            filepath, _ = QFileDialog.getSaveFileName(
                self, f"Export {fmt.label} Report", default_name, filter_str
            )
            if not filepath:
                return

            message = self._controller.export(report, filepath, fmt)
            self._banner.show_success(f"{message} Saved to: {filepath}")
        except ValidationError as exc:
            self._banner.show_error(exc.message)
        except Exception as exc:
            self._banner.show_error(f"Export failed: {exc}")

    def _make_summary_card(self, card: ReportSummaryCard) -> QFrame:
        frame = QFrame()
        frame.setStyleSheet(f"""
            QFrame {{
                background-color: {Colors.BACKGROUND};
                border: 1px solid {Colors.BORDER};
                border-left: 4px solid {card.accent};
                border-radius: 10px;
            }}
        """)
        layout = QVBoxLayout(frame)
        layout.setContentsMargins(14, 10, 14, 10)

        title = QLabel(card.title)
        title.setStyleSheet(f"color: {Colors.TEXT_MUTED}; font-size: 12px; font-weight: 600;")
        layout.addWidget(title)

        value = QLabel(card.value)
        value.setStyleSheet(f"color: {card.accent}; font-size: 20px; font-weight: 800;")
        layout.addWidget(value)
        return frame

    @staticmethod
    def _label(text: str) -> QLabel:
        lbl = QLabel(text)
        lbl.setStyleSheet(f"color: {Colors.TEXT_MUTED}; font-weight: 600;")
        return lbl

    @staticmethod
    def _card_style() -> str:
        return f"""
            QFrame {{
                background-color: {Colors.CARD};
                border: 1px solid {Colors.BORDER};
                border-radius: 14px;
            }}
        """

    @staticmethod
    def _input_style() -> str:
        return f"""
            QComboBox, QSpinBox, QDateEdit {{
                background-color: {Colors.BACKGROUND};
                border: 1px solid {Colors.BORDER};
                border-radius: 8px;
                padding: 8px 14px;
                color: {Colors.TEXT};
            }}
            QComboBox:focus, QSpinBox:focus, QDateEdit:focus {{
                border-color: {Colors.PRIMARY};
            }}
        """
