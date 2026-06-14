"""Tests for transaction management service."""

from datetime import date
from decimal import Decimal

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.database.base import Base
import app.models  # noqa: F401
from app.models.category import Category, CategoryType
from app.models.transaction import TransactionType
from app.services.transaction_service import TransactionService
from app.services.dashboard_service import DashboardService
from app.services.exceptions import (
    ValidationError,
    TransactionNotFoundError,
    CategoryNotFoundError,
)


@pytest.fixture
def db_engine():
    engine = create_engine("sqlite:///:memory:", future=True)
    Base.metadata.create_all(engine)
    yield engine
    engine.dispose()


@pytest.fixture
def services(db_engine, monkeypatch):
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

    monkeypatch.setattr("app.services.transaction_service.session_scope", mock_session_scope)
    monkeypatch.setattr("app.services.dashboard_service.session_scope", mock_session_scope)

    # Seed categories
    income_cat = Category(name="Salary", type=CategoryType.INCOME)
    expense_cat = Category(name="Food", type=CategoryType.EXPENSE)
    session.add_all([income_cat, expense_cat])
    session.commit()

    tx_service = TransactionService()
    dash_service = DashboardService()
    return tx_service, dash_service, session, income_cat.id, expense_cat.id


class TestTransactionCreate:
    def test_create_income(self, services):
        tx_service, _, _, income_id, _ = services
        result = tx_service.create(
            user_id=1,
            amount="50000",
            category_id=income_id,
            description="June salary",
            transaction_type=TransactionType.INCOME,
            transaction_date=date(2026, 6, 1),
        )
        assert result.amount == Decimal("50000.00")
        assert result.category_name == "Salary"
        assert result.transaction_type == TransactionType.INCOME

    def test_create_expense(self, services):
        tx_service, _, _, _, expense_id = services
        result = tx_service.create(
            user_id=1,
            amount="1500.50",
            category_id=expense_id,
            description="Lunch",
            transaction_type=TransactionType.EXPENSE,
            transaction_date=date(2026, 6, 14),
        )
        assert result.amount == Decimal("1500.50")

    def test_create_invalid_amount(self, services):
        tx_service, _, _, income_id, _ = services
        with pytest.raises(ValidationError) as exc:
            tx_service.create(
                user_id=1,
                amount="-100",
                category_id=income_id,
                description="",
                transaction_type=TransactionType.INCOME,
                transaction_date=date.today(),
            )
        assert "amount" in exc.value.field_errors

    def test_create_type_mismatch(self, services):
        tx_service, _, _, income_id, _ = services
        with pytest.raises(ValidationError):
            tx_service.create(
                user_id=1,
                amount="100",
                category_id=income_id,
                description="",
                transaction_type=TransactionType.EXPENSE,
                transaction_date=date.today(),
            )

    def test_create_invalid_category(self, services):
        tx_service, _, _, _, _ = services
        with pytest.raises(CategoryNotFoundError):
            tx_service.create(
                user_id=1,
                amount="100",
                category_id=999,
                description="",
                transaction_type=TransactionType.INCOME,
                transaction_date=date.today(),
            )


class TestTransactionUpdate:
    def test_update_transaction(self, services):
        tx_service, _, _, income_id, _ = services
        created = tx_service.create(
            user_id=1,
            amount="1000",
            category_id=income_id,
            description="Old",
            transaction_type=TransactionType.INCOME,
            transaction_date=date(2026, 6, 1),
        )
        updated = tx_service.update(
            user_id=1,
            transaction_id=created.id,
            amount="2000",
            category_id=income_id,
            description="Updated",
            transaction_type=TransactionType.INCOME,
            transaction_date=date(2026, 6, 2),
        )
        assert updated.amount == Decimal("2000.00")
        assert updated.description == "Updated"

    def test_update_not_found(self, services):
        tx_service, _, _, income_id, _ = services
        with pytest.raises(TransactionNotFoundError):
            tx_service.update(
                user_id=1,
                transaction_id=999,
                amount="100",
                category_id=income_id,
                description="",
                transaction_type=TransactionType.INCOME,
                transaction_date=date.today(),
            )


class TestTransactionDelete:
    def test_delete_transaction(self, services):
        tx_service, _, _, income_id, _ = services
        created = tx_service.create(
            user_id=1,
            amount="500",
            category_id=income_id,
            description="Temp",
            transaction_type=TransactionType.INCOME,
            transaction_date=date.today(),
        )
        message = tx_service.delete(user_id=1, transaction_id=created.id)
        assert "deleted" in message.lower()

    def test_delete_not_found(self, services):
        tx_service, _, _, _, _ = services
        with pytest.raises(TransactionNotFoundError):
            tx_service.delete(user_id=1, transaction_id=999)


class TestTransactionSearch:
    def test_search_by_description(self, services):
        tx_service, _, _, income_id, expense_id = services
        tx_service.create(
            user_id=1, amount="100", category_id=income_id,
            description="Freelance project", transaction_type=TransactionType.INCOME,
            transaction_date=date(2026, 6, 1),
        )
        tx_service.create(
            user_id=1, amount="50", category_id=expense_id,
            description="Coffee", transaction_type=TransactionType.EXPENSE,
            transaction_date=date(2026, 6, 2),
        )
        results = tx_service.search(user_id=1, query="coffee")
        assert len(results) == 1
        assert results[0].description == "Coffee"

    def test_filter_by_category(self, services):
        tx_service, _, _, income_id, expense_id = services
        tx_service.create(
            user_id=1, amount="100", category_id=income_id,
            description="A", transaction_type=TransactionType.INCOME,
            transaction_date=date(2026, 6, 1),
        )
        tx_service.create(
            user_id=1, amount="50", category_id=expense_id,
            description="B", transaction_type=TransactionType.EXPENSE,
            transaction_date=date(2026, 6, 2),
        )
        results = tx_service.search(user_id=1, category_id=expense_id)
        assert len(results) == 1
        assert results[0].category_id == expense_id

    def test_filter_by_date(self, services):
        tx_service, _, _, income_id, expense_id = services
        tx_service.create(
            user_id=1, amount="100", category_id=income_id,
            description="Old", transaction_type=TransactionType.INCOME,
            transaction_date=date(2026, 5, 1),
        )
        tx_service.create(
            user_id=1, amount="50", category_id=expense_id,
            description="New", transaction_type=TransactionType.EXPENSE,
            transaction_date=date(2026, 6, 14),
        )
        results = tx_service.search(
            user_id=1,
            date_from=date(2026, 6, 1),
            date_to=date(2026, 6, 30),
        )
        assert len(results) == 1
        assert results[0].description == "New"


class TestDashboardIntegration:
    def test_dashboard_updates_after_transaction(self, services):
        tx_service, dash_service, _, income_id, expense_id = services
        tx_service.create(
            user_id=1, amount="10000", category_id=income_id,
            description="Salary", transaction_type=TransactionType.INCOME,
            transaction_date=date(2026, 6, 1),
        )
        tx_service.create(
            user_id=1, amount="3000", category_id=expense_id,
            description="Rent", transaction_type=TransactionType.EXPENSE,
            transaction_date=date(2026, 6, 5),
        )
        metrics = dash_service.get_metrics(user_id=1, month=6, year=2026)
        assert metrics.monthly_income == Decimal("10000.00")
        assert metrics.monthly_expense == Decimal("3000.00")
        assert metrics.savings == Decimal("7000.00")
        assert metrics.total_balance == Decimal("7000.00")
