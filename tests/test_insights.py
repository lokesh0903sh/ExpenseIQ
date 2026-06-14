"""Tests for the Smart Insights Engine."""

from datetime import date
from decimal import Decimal

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.database.base import Base
import app.models  # noqa: F401
from app.models.category import Category, CategoryType
from app.models.transaction import Transaction, TransactionType, PaymentMethod
from app.models.budget import Budget
from app.services.insights_service import InsightsService


@pytest.fixture
def db_engine():
    engine = create_engine("sqlite:///:memory:", future=True)
    Base.metadata.create_all(engine)
    yield engine
    engine.dispose()


@pytest.fixture
def insights_setup(db_engine, monkeypatch):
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

    monkeypatch.setattr("app.services.insights_service.session_scope", mock_session_scope)
    monkeypatch.setattr("app.services.budget_service.session_scope", mock_session_scope)

    food = Category(name="Food", type=CategoryType.EXPENSE)
    travel = Category(name="Travel", type=CategoryType.EXPENSE)
    salary = Category(name="Salary", type=CategoryType.INCOME)
    session.add_all([food, travel, salary])
    session.flush()

    session.add(Budget(
        category_id=food.id,
        limit_amount=Decimal("10000"),
        month=6,
        year=2026,
    ))
    session.add(Budget(
        category_id=travel.id,
        limit_amount=Decimal("5000"),
        month=6,
        year=2026,
    ))

    session.add_all([
        Transaction(
            user_id=1, category_id=salary.id, amount=Decimal("50000"),
            transaction_type=TransactionType.INCOME,
            transaction_date=date(2026, 6, 1),
            payment_method=PaymentMethod.CASH,
        ),
        Transaction(
            user_id=1, category_id=food.id, amount=Decimal("8000"),
            transaction_type=TransactionType.EXPENSE,
            transaction_date=date(2026, 6, 10),
            payment_method=PaymentMethod.CASH,
        ),
        Transaction(
            user_id=1, category_id=travel.id, amount=Decimal("2000"),
            transaction_type=TransactionType.EXPENSE,
            transaction_date=date(2026, 6, 12),
            payment_method=PaymentMethod.CASH,
        ),
        Transaction(
            user_id=1, category_id=food.id, amount=Decimal("5000"),
            transaction_type=TransactionType.EXPENSE,
            transaction_date=date(2026, 5, 15),
            payment_method=PaymentMethod.CASH,
        ),
    ])
    session.commit()

    return InsightsService(), session, food.id, travel.id


class TestInsightsService:
    def test_generates_four_insights(self, insights_setup):
        service, _, _, _ = insights_setup
        snapshot = service.generate(1, month=6, year=2026)

        assert len(snapshot.insights) == 4
        keys = {i.key for i in snapshot.insights}
        assert keys == {
            "top_category", "spending_growth", "savings_rate", "budget_utilization"
        }

    def test_top_expense_category(self, insights_setup):
        service, _, _, _ = insights_setup
        snapshot = service.generate(1, month=6, year=2026)
        insight = snapshot.by_key()["top_category"]

        assert insight.value == "Food"
        assert "8,000" in insight.detail
        assert insight.has_data

    def test_monthly_spending_growth(self, insights_setup):
        service, _, _, _ = insights_setup
        snapshot = service.generate(1, month=6, year=2026)
        insight = snapshot.by_key()["spending_growth"]

        assert insight.value == "+100.0%"
        assert insight.trend == "up"
        assert "10,000" in insight.detail

    def test_savings_rate(self, insights_setup):
        service, _, _, _ = insights_setup
        snapshot = service.generate(1, month=6, year=2026)
        insight = snapshot.by_key()["savings_rate"]

        assert insight.value == "80.0%"
        assert "40,000" in insight.detail
        assert insight.trend == "up"

    def test_budget_utilization(self, insights_setup):
        service, _, _, _ = insights_setup
        snapshot = service.generate(1, month=6, year=2026)
        insight = snapshot.by_key()["budget_utilization"]

        assert insight.value == "60%"
        assert "on track" in insight.detail
        assert insight.has_data

    def test_empty_data_insights(self, insights_setup):
        service, _, _, _ = insights_setup
        snapshot = service.generate(1, month=1, year=2020)

        top = snapshot.by_key()["top_category"]
        growth = snapshot.by_key()["spending_growth"]
        savings = snapshot.by_key()["savings_rate"]

        assert not top.has_data
        assert growth.value == "0%"
        assert savings.value == "N/A"

    def test_spending_decrease(self, insights_setup):
        service, session, food_id, _ = insights_setup
        session.add(Transaction(
            user_id=1, category_id=food_id, amount=Decimal("12000"),
            transaction_type=TransactionType.EXPENSE,
            transaction_date=date(2026, 4, 10),
            payment_method=PaymentMethod.CASH,
        ))
        session.commit()

        snapshot = service.generate(1, month=5, year=2026)
        insight = snapshot.by_key()["spending_growth"]

        assert insight.trend == "down"
        assert "-58.3%" in insight.value or "-58.4%" in insight.value
