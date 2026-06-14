"""Tests for reports service, controller, and exporters."""

import tempfile
from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.database.base import Base
import app.models  # noqa: F401
from app.models.category import Category, CategoryType
from app.models.transaction import Transaction, TransactionType, PaymentMethod
from app.services.report_service import ReportService, ReportType
from app.controllers.reports_controller import ReportsController, ExportFormat
from app.services.session_manager import AuthUser
from app.services.exceptions import ValidationError
from app.reports.pdf_exporter import PDFReportExporter
from app.reports.excel_exporter import ExcelReportExporter
from app.reports.csv_exporter import CSVReportExporter


@pytest.fixture
def db_engine():
    engine = create_engine("sqlite:///:memory:", future=True)
    Base.metadata.create_all(engine)
    yield engine
    engine.dispose()


@pytest.fixture
def reports_setup(db_engine, monkeypatch):
    Session = sessionmaker(bind=db_engine)
    session = Session()

    from contextlib import contextmanager

    @contextmanager
    def mock_session_scope():
        try:
            yield session
            session.commit()
        except Exception:
            session.rollback()
            raise

    monkeypatch.setattr("app.services.analytics_service.session_scope", mock_session_scope)
    monkeypatch.setattr("app.services.report_service.session_scope", mock_session_scope)

    food = Category(name="Food", type=CategoryType.EXPENSE)
    salary = Category(name="Salary", type=CategoryType.INCOME)
    session.add_all([food, salary])
    session.flush()

    transactions = [
        Transaction(
            user_id=1, category_id=salary.id, amount=Decimal("50000"),
            transaction_type=TransactionType.INCOME,
            transaction_date=date(2026, 5, 1),
            payment_method=PaymentMethod.CASH,
            description="May salary",
        ),
        Transaction(
            user_id=1, category_id=food.id, amount=Decimal("3000"),
            transaction_type=TransactionType.EXPENSE,
            transaction_date=date(2026, 5, 10),
            payment_method=PaymentMethod.CASH,
            description="Groceries",
        ),
        Transaction(
            user_id=1, category_id=salary.id, amount=Decimal("50000"),
            transaction_type=TransactionType.INCOME,
            transaction_date=date(2026, 6, 1),
            payment_method=PaymentMethod.CASH,
            description="June salary",
        ),
        Transaction(
            user_id=1, category_id=food.id, amount=Decimal("4500"),
            transaction_type=TransactionType.EXPENSE,
            transaction_date=date(2026, 6, 14),
            payment_method=PaymentMethod.CASH,
            description="Dining",
        ),
    ]
    session.add_all(transactions)
    session.commit()

    service = ReportService()
    user = AuthUser(id=1, username="testuser", email="t@test.com")
    controller = ReportsController(user, service)
    return service, controller, user


class TestReportService:
    def test_monthly_expense_report(self, reports_setup):
        service, _, user = reports_setup
        report = service.build_monthly_expense_report(user, 6, 2026)

        assert report.report_type == ReportType.MONTHLY_EXPENSE
        assert report.period_label == "June 2026"
        assert report.transaction_count == 2
        assert report.total_income == 50000.0
        assert report.total_expense == 4500.0
        assert len(report.summary_cards) == 4
        assert "Description" in report.transactions_df.columns
        assert "Groceries" not in report.transactions_df["Description"].values
        assert "Dining" in report.transactions_df["Description"].values

    def test_yearly_summary(self, reports_setup):
        service, _, user = reports_setup
        report = service.build_yearly_summary(user, 2026)

        assert report.report_type == ReportType.YEARLY_SUMMARY
        assert report.period_label == "2026"
        assert report.transaction_count == 4
        assert report.total_income == 100000.0
        assert report.net_savings == 92500.0
        assert report.category_breakdown.has_data

    def test_category_wise_report(self, reports_setup):
        service, _, user = reports_setup
        report = service.build_category_report(
            user, date(2026, 5, 1), date(2026, 6, 30)
        )

        assert report.report_type == ReportType.CATEGORY_WISE
        assert report.transaction_count == 4
        assert not report.category_df.empty
        assert "Food" in report.category_df["Category"].values

    def test_empty_period(self, reports_setup):
        service, _, user = reports_setup
        report = service.build_yearly_summary(user, 2020)

        assert report.transaction_count == 0
        assert not report.has_data


class TestReportsController:
    def test_preview_monthly(self, reports_setup):
        _, controller, _ = reports_setup
        report = controller.preview_monthly(6, 2026)

        assert controller.last_report is report
        assert report.total_expense == 4500.0

    def test_preview_category_invalid_dates(self, reports_setup):
        _, controller, _ = reports_setup
        with pytest.raises(ValidationError):
            controller.preview_category(date(2026, 6, 30), date(2026, 1, 1))

    def test_default_filename(self, reports_setup):
        _, controller, _ = reports_setup
        report = controller.preview_yearly(2026)
        name = controller.default_filename(report, ExportFormat.PDF)

        assert name.endswith(".pdf")
        assert "yearly-summary" in name
        assert "2026" in name

    def test_export_all_formats(self, reports_setup):
        _, controller, _ = reports_setup
        report = controller.preview_yearly(2026)

        with tempfile.TemporaryDirectory() as tmp:
            pdf_path = str(Path(tmp) / "report.pdf")
            xlsx_path = str(Path(tmp) / "report.xlsx")
            csv_path = str(Path(tmp) / "report.csv")

            controller.export(report, pdf_path, ExportFormat.PDF)
            controller.export(report, xlsx_path, ExportFormat.EXCEL)
            controller.export(report, csv_path, ExportFormat.CSV)

            assert Path(pdf_path).exists() and Path(pdf_path).stat().st_size > 0
            assert Path(xlsx_path).exists() and Path(xlsx_path).stat().st_size > 0
            assert Path(csv_path).exists()
            assert Path(tmp, "report_summary.csv").exists()


class TestReportExporters:
    def test_pdf_exporter(self, reports_setup):
        service, _, user = reports_setup
        report = service.build_monthly_expense_report(user, 6, 2026)
        exporter = PDFReportExporter()

        with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as f:
            path = f.name

        try:
            exporter.export(report, path)
            assert Path(path).stat().st_size > 1000
        finally:
            Path(path).unlink(missing_ok=True)

    def test_excel_exporter(self, reports_setup):
        service, _, user = reports_setup
        report = service.build_yearly_summary(user, 2026)
        exporter = ExcelReportExporter()

        with tempfile.NamedTemporaryFile(suffix=".xlsx", delete=False) as f:
            path = f.name

        try:
            exporter.export(report, path)
            assert Path(path).stat().st_size > 500
        finally:
            Path(path).unlink(missing_ok=True)

    def test_csv_exporter(self, reports_setup):
        service, _, user = reports_setup
        report = service.build_category_report(
            user, date(2026, 1, 1), date(2026, 12, 31)
        )
        exporter = CSVReportExporter()

        with tempfile.TemporaryDirectory() as tmp:
            csv_path = str(Path(tmp) / "category_report.csv")
            exporter.export(report, csv_path)

            assert Path(csv_path).exists()
            assert Path(tmp, "category_report_summary.csv").exists()
            content = Path(csv_path).read_text()
            assert "Date" in content or "Message" in content
