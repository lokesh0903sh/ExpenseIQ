"""Tests for budget management service."""

from datetime import date
from decimal import Decimal

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.database.base import Base
import app.models  # noqa: F401
from app.models.category import Category, CategoryType
from app.models.transaction import Transaction, TransactionType, PaymentMethod
from app.services.budget_service import BudgetService, WARNING_THRESHOLD, DANGER_THRESHOLD
from app.services.exceptions import (
    ValidationError,
    BudgetNotFoundError,
    DuplicateBudgetError,
)


@pytest.fixture
def budget_service(db_engine, monkeypatch):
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

    monkeypatch.setattr("app.services.budget_service.session_scope", mock_session_scope)

    food = Category(name="Food", type=CategoryType.EXPENSE)
    travel = Category(name="Travel", type=CategoryType.EXPENSE)
    salary = Category(name="Salary", type=CategoryType.INCOME)
    session.add_all([food, travel, salary])
    session.commit()

    return BudgetService(), session, food.id, travel.id, salary.id


@pytest.fixture
def db_engine():
    engine = create_engine("sqlite:///:memory:", future=True)
    Base.metadata.create_all(engine)
    yield engine
    engine.dispose()


def _add_expense(session, user_id, category_id, amount, tx_date):
    tx = Transaction(
        user_id=user_id,
        category_id=category_id,
        amount=Decimal(str(amount)),
        transaction_type=TransactionType.EXPENSE,
        transaction_date=tx_date,
        payment_method=PaymentMethod.CASH,
    )
    session.add(tx)
    session.flush()


class TestBudgetCreate:
    def test_create_budget(self, budget_service):
        service, _, food_id, _, _ = budget_service
        result = service.create(user_id=1, category_id=food_id, amount="5000", month=6, year=2026)
        assert result.amount == Decimal("5000.00")
        assert result.category_name == "Food"
        assert result.spent == Decimal("0")
        assert result.status == "ok"

    def test_create_duplicate(self, budget_service):
        service, _, food_id, _, _ = budget_service
        service.create(user_id=1, category_id=food_id, amount="5000", month=6, year=2026)
        with pytest.raises(DuplicateBudgetError):
            service.create(user_id=1, category_id=food_id, amount="6000", month=6, year=2026)

    def test_create_income_category_rejected(self, budget_service):
        service, _, _, _, salary_id = budget_service
        with pytest.raises(ValidationError):
            service.create(user_id=1, category_id=salary_id, amount="5000", month=6, year=2026)

    def test_create_invalid_amount(self, budget_service):
        service, _, food_id, _, _ = budget_service
        with pytest.raises(ValidationError):
            service.create(user_id=1, category_id=food_id, amount="-100", month=6, year=2026)


class TestBudgetProgress:
    def test_warning_at_80_percent(self, budget_service):
        service, session, food_id, _, _ = budget_service
        service.create(user_id=1, category_id=food_id, amount="5000", month=6, year=2026)
        _add_expense(session, 1, food_id, 4000, date(2026, 6, 10))
        session.commit()

        budgets = service.list_with_progress(user_id=1, month=6, year=2026)
        assert budgets[0].progress_percentage == 80.0
        assert budgets[0].status == "warning"

    def test_danger_over_100_percent(self, budget_service):
        service, session, food_id, _, _ = budget_service
        service.create(user_id=1, category_id=food_id, amount="5000", month=6, year=2026)
        _add_expense(session, 1, food_id, 5500, date(2026, 6, 15))
        session.commit()

        budgets = service.list_with_progress(user_id=1, month=6, year=2026)
        assert budgets[0].progress_percentage == 110.0
        assert budgets[0].status == "danger"
        assert budgets[0].remaining == Decimal("-500.00")

    def test_remaining_calculation(self, budget_service):
        service, session, food_id, _, _ = budget_service
        service.create(user_id=1, category_id=food_id, amount="5000", month=6, year=2026)
        _add_expense(session, 1, food_id, 3500, date(2026, 6, 5))
        session.commit()

        budgets = service.list_with_progress(user_id=1, month=6, year=2026)
        assert budgets[0].remaining == Decimal("1500.00")
        assert budgets[0].spent == Decimal("3500.00")


class TestBudgetUpdateDelete:
    def test_update_budget(self, budget_service):
        service, _, food_id, _, _ = budget_service
        created = service.create(user_id=1, category_id=food_id, amount="5000", month=6, year=2026)
        updated = service.update(
            user_id=1, budget_id=created.id,
            category_id=food_id, amount="6000", month=6, year=2026,
        )
        assert updated.amount == Decimal("6000.00")

    def test_delete_budget(self, budget_service):
        service, _, food_id, _, _ = budget_service
        created = service.create(user_id=1, category_id=food_id, amount="5000", month=6, year=2026)
        message = service.delete(created.id)
        assert "deleted" in message.lower()

    def test_delete_not_found(self, budget_service):
        service, _, _, _, _ = budget_service
        with pytest.raises(BudgetNotFoundError):
            service.delete(999)


class TestBudgetAlerts:
    def test_get_alerts(self, budget_service):
        service, session, food_id, travel_id, _ = budget_service
        service.create(user_id=1, category_id=food_id, amount="5000", month=6, year=2026)
        service.create(user_id=1, category_id=travel_id, amount="3000", month=6, year=2026)
        _add_expense(session, 1, food_id, 4500, date(2026, 6, 1))
        _add_expense(session, 1, travel_id, 3500, date(2026, 6, 2))
        session.commit()

        budgets = service.list_with_progress(user_id=1, month=6, year=2026)
        alerts = service.get_alerts(budgets)
        assert len(alerts) == 2

    def test_threshold_constants(self):
        assert WARNING_THRESHOLD == 80.0
        assert DANGER_THRESHOLD == 100.0
