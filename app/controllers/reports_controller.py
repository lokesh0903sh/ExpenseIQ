"""
Reports controller (Controller layer).

Coordinates report generation and export across formats.
"""

from datetime import date
from enum import Enum

from app.services.report_service import ReportService, ReportData, ReportType
from app.services.session_manager import AuthUser
from app.reports.pdf_exporter import PDFReportExporter
from app.reports.excel_exporter import ExcelReportExporter
from app.reports.csv_exporter import CSVReportExporter
from app.services.exceptions import ValidationError


class ExportFormat(str, Enum):
    """Supported export file formats."""

    PDF = "pdf"
    EXCEL = "excel"
    CSV = "csv"

    @property
    def label(self) -> str:
        return {"pdf": "PDF", "excel": "Excel", "csv": "CSV"}[self.value]

    @property
    def extension(self) -> str:
        return {"pdf": ".pdf", "excel": ".xlsx", "csv": ".csv"}[self.value]


class ReportsController:
    """
    MVC controller for the reports module.

    Builds report data and dispatches to format-specific exporters.
    """

    def __init__(
        self,
        user: AuthUser,
        service: ReportService | None = None,
    ) -> None:
        self._user = user
        self._service = service or ReportService()
        self._pdf = PDFReportExporter()
        self._excel = ExcelReportExporter()
        self._csv = CSVReportExporter()
        self._last_report: ReportData | None = None

    @property
    def last_report(self) -> ReportData | None:
        return self._last_report

    def preview_monthly(self, month: int, year: int) -> ReportData:
        report = self._service.build_monthly_expense_report(self._user, month, year)
        self._last_report = report
        return report

    def preview_yearly(self, year: int) -> ReportData:
        report = self._service.build_yearly_summary(self._user, year)
        self._last_report = report
        return report

    def preview_category(self, date_from: date, date_to: date) -> ReportData:
        if date_from > date_to:
            raise ValidationError("Start date must be before end date.")
        report = self._service.build_category_report(self._user, date_from, date_to)
        self._last_report = report
        return report

    def export(self, report: ReportData, filepath: str, fmt: ExportFormat) -> str:
        """
        Export a report to the specified format.

        Returns:
            Success message string.
        """
        if fmt == ExportFormat.PDF:
            self._pdf.export(report, filepath)
        elif fmt == ExportFormat.EXCEL:
            self._excel.export(report, filepath)
        elif fmt == ExportFormat.CSV:
            self._csv.export(report, filepath)

        return f"Report exported successfully as {fmt.label}."

    def default_filename(self, report: ReportData, fmt: ExportFormat) -> str:
        """Generate a default export filename."""
        slug = report.report_type.value.replace("_", "-")
        period = report.period_label.replace(" ", "_").replace("—", "to")
        return f"expenseiq_{slug}_{period}{fmt.extension}"
