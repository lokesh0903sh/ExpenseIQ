"""
Excel report exporter using Pandas.

Generates multi-sheet workbooks with summary, charts data, and transactions.
"""

import io
from typing import Optional

import pandas as pd

from app.services.report_service import ReportData
from app.reports.chart_renderer import render_chart_to_png


class ExcelReportExporter:
    """Exports ReportData to a formatted Excel workbook."""

    def export(self, report: ReportData, filepath: str) -> None:
        """Write a multi-sheet Excel report."""
        with pd.ExcelWriter(filepath, engine="openpyxl") as writer:
            self._write_summary_sheet(report, writer)
            self._write_category_sheet(report, writer)
            self._write_transactions_sheet(report, writer)
            self._write_charts_data_sheet(report, writer)

        self._apply_basic_formatting(filepath)

    def _write_summary_sheet(self, report: ReportData, writer) -> None:
        summary_rows = [
            ["ExpenseIQ Financial Report"],
            [report.title],
            ["Period", report.period_label],
            ["User", report.username],
            ["Generated", report.generated_at.strftime("%d %b %Y %H:%M")],
            [],
            ["Summary Metrics"],
        ]
        for card in report.summary_cards:
            summary_rows.append([card.title, card.value])

        summary_rows.extend([
            [],
            ["Total Income", report.total_income],
            ["Total Expenses", report.total_expense],
            ["Net Savings", report.net_savings],
            ["Transaction Count", report.transaction_count],
        ])

        pd.DataFrame(summary_rows).to_excel(
            writer, sheet_name="Summary", index=False, header=False
        )

    def _write_category_sheet(self, report: ReportData, writer) -> None:
        if report.category_df.empty:
            pd.DataFrame({"Message": ["No category data"]}).to_excel(
                writer, sheet_name="Categories", index=False
            )
        else:
            report.category_df.to_excel(writer, sheet_name="Categories", index=False)

    def _write_transactions_sheet(self, report: ReportData, writer) -> None:
        if report.transactions_df.empty:
            pd.DataFrame({"Message": ["No transactions"]}).to_excel(
                writer, sheet_name="Transactions", index=False
            )
        else:
            report.transactions_df.to_excel(writer, sheet_name="Transactions", index=False)

    def _write_charts_data_sheet(self, report: ReportData, writer) -> None:
        rows = []

        if report.monthly_expenses.has_data:
            rows.append(["Monthly Expenses"])
            rows.append(["Month", "Amount"])
            for label, val in zip(
                report.monthly_expenses.labels,
                report.monthly_expenses.values,
            ):
                rows.append([label, val])
            rows.append([])

        if report.category_breakdown.has_data:
            rows.append(["Category Breakdown"])
            rows.append(["Category", "Amount"])
            for label, val in zip(
                report.category_breakdown.labels,
                report.category_breakdown.values,
            ):
                rows.append([label, val])
            rows.append([])

        if report.savings_trend.has_data:
            rows.append(["Savings Trend"])
            rows.append(["Month", "Savings"])
            for label, val in zip(
                report.savings_trend.labels,
                report.savings_trend.values,
            ):
                rows.append([label, val])

        if rows:
            pd.DataFrame(rows).to_excel(
                writer, sheet_name="Chart Data", index=False, header=False
            )

    def _apply_basic_formatting(self, filepath: str) -> None:
        """Apply column width adjustments to the workbook."""
        try:
            from openpyxl import load_workbook
            wb = load_workbook(filepath)
            for sheet in wb.worksheets:
                for col in sheet.columns:
                    max_len = 0
                    col_letter = col[0].column_letter
                    for cell in col:
                        if cell.value:
                            max_len = max(max_len, len(str(cell.value)))
                    sheet.column_dimensions[col_letter].width = min(max_len + 4, 40)
            wb.save(filepath)
        except Exception:
            pass
