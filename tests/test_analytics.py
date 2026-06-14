"""Tests for analytics service and controller."""

from datetime import date
from decimal import Decimal

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.database.base import Base
import app.models  # noqa: F401
from app.models.category import Category, CategoryType
from app.models.transaction import Transaction, TransactionType, PaymentMethod
from app.services.analytics_service import AnalyticsService, AnalyticsFilter
from app.controllers.analytics_controller import AnalyticsController
from app.services.session_manager import AuthUser


@pytest.fixture
def db_engine():
    engine = create_engine("sqlite:///:memory:", future=True)
    Base.metadata.create_all(engine)
    yield engine
    engine.dispose()


@pytest.fixture
def analytics_setup(db_engine, monkeypatch):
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
        ),
        Transaction(
            user_id=1, category_id=food.id, amount=Decimal("3000"),
            transaction_type=TransactionType.EXPENSE,
            transaction_date=date(2026, 5, 10),
            payment_method=PaymentMethod.CASH,
        ),
        Transaction(
            user_id=1, category_id=salary.id, amount=Decimal("50000"),
            transaction_type=TransactionType.INCOME,
            transaction_date=date(2026, 6, 1),
            payment_method=PaymentMethod.CASH,
        ),
        Transaction(
            user_id=1, category_id=food.id, amount=Decimal("4500"),
            transaction_type=TransactionType.EXPENSE,
            transaction_date=date(2026, 6, 14),
            payment_method=PaymentMethod.CASH,
        ),
    ]
    session.add_all(transactions)
    session.commit()

    service = AnalyticsService()
    user = AuthUser(id=1, username="test", email="t@test.com")
    controller = AnalyticsController(user, service)
    return service, controller, food.id, salary.id


class TestAnalyticsService:
    def test_monthly_expenses_chart(self, analytics_setup):
        service, _, _, _ = analytics_setup
        filt = AnalyticsFilter(date_from=date(2026, 1, 1), date_to=date(2026, 12, 31))
        data = service.get_analytics(1, filt)

        assert data.monthly_expenses.has_data
        assert len(data.monthly_expenses.labels) == 2
        assert data.monthly_expenses.chart_type == "bar"
        assert sum(data.monthly_expenses.values) == 7500.0

    def test_category_pie_chart(self, analytics_setup):
        service, _, _, _ = analytics_setup
        filt = AnalyticsFilter(date_from=date(2026, 1, 1), date_to=date(2026, 12, 31))
        data = service.get_analytics(1, filt)

        assert data.category_breakdown.has_data
        assert data.category_breakdown.chart_type == "pie"
        assert "Food" in data.category_breakdown.labels

    def test_savings_trend_chart(self, analytics_setup):
        service, _, _, _ = analytics_setup
        filt = AnalyticsFilter(date_from=date(2026, 1, 1), date_to=date(2026, 12, 31))
        data = service.get_analytics(1, filt)

        assert data.savings_trend.has_data
        assert data.savings_trend.chart_type == "line"
        assert len(data.savings_trend.values) == 2
        assert data.savings_trend.values[0] == 47000.0
        assert data.savings_trend.values[1] == 45500.0

    def test_summary_totals(self, analytics_setup):
        service, _, _, _ = analytics_setup
        filt = AnalyticsFilter(date_from=date(2026, 1, 1), date_to=date(2026, 12, 31))
        data = service.get_analytics(1, filt)

        assert data.total_income == 100000.0
        assert data.total_expense == 7500.0
        assert data.net_savings == 92500.0

    def test_empty_data(self, analytics_setup):
        service, _, _, _ = analytics_setup
        filt = AnalyticsFilter(date_from=date(2020, 1, 1), date_to=date(2020, 12, 31))
        data = service.get_analytics(1, filt)

        assert not data.monthly_expenses.has_data
        assert not data.category_breakdown.has_data
        assert not data.savings_trend.has_data


class TestAnalyticsController:
    def test_preset_filter(self, analytics_setup):
        _, controller, _, _ = analytics_setup
        data = controller.set_preset_filter(12)
        assert data.total_income > 0

    def test_custom_filter(self, analytics_setup):
        _, controller, _, _ = analytics_setup
        data = controller.set_custom_filter(
            date(2026, 6, 1), date(2026, 6, 30)
        )
        assert data.total_expense == 4500.0
        assert data.total_income == 50000.0

    def test_refresh(self, analytics_setup):
        _, controller, _, _ = analytics_setup
        controller.set_preset_filter(6)
        data = controller.refresh()
        assert data.net_savings == 92500.0
