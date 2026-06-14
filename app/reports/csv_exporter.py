"""
CSV report exporter using Pandas.

Exports summary metadata and transaction details as CSV files.
"""

from pathlib import Path

import pandas as pd

from app.services.report_service import ReportData


class CSVReportExporter:
    """Exports ReportData to CSV format."""

    def export(self, report: ReportData, filepath: str) -> None:
        """
        Write CSV report files.

        Creates a main transactions CSV and a companion summary CSV
        with _summary suffix.
        """
        base = Path(filepath)
        summary_path = base.parent / f"{base.stem}_summary{base.suffix}"

        self._export_summary(report, str(summary_path))
        self._export_transactions(report, filepath)

    def _export_summary(self, report: ReportData, filepath: str) -> None:
        rows = [
            {"Field": "Report", "Value": report.title},
            {"Field": "Period", "Value": report.period_label},
            {"Field": "User", "Value": report.username},
            {"Field": "Generated", "Value": report.generated_at.strftime("%d %b %Y %H:%M")},
            {"Field": "Total Income", "Value": report.total_income},
            {"Field": "Total Expenses", "Value": report.total_expense},
            {"Field": "Net Savings", "Value": report.net_savings},
            {"Field": "Transactions", "Value": report.transaction_count},
        ]
        for card in report.summary_cards:
            rows.append({"Field": card.title, "Value": card.value})

        pd.DataFrame(rows).to_csv(filepath, index=False)

    def _export_transactions(self, report: ReportData, filepath: str) -> None:
        if report.transactions_df.empty:
            pd.DataFrame({"Message": ["No transactions in this period"]}).to_csv(
                filepath, index=False
            )
        else:
            report.transactions_df.to_csv(filepath, index=False)

        if not report.category_df.empty:
            cat_path = Path(filepath)
            category_file = cat_path.parent / f"{cat_path.stem}_categories{cat_path.suffix}"
            report.category_df.to_csv(str(category_file), index=False)
