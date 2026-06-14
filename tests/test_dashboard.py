"""Tests for dashboard service metrics computation."""

from datetime import date
from decimal import Decimal

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.database.base import Base
import app.models  # noqa: F401
from app.models.category import Category, CategoryType
from app.models.transaction import Transaction, TransactionType, PaymentMethod
from app.services.dashboard_service import DashboardService


@pytest.fixture
def dashboard_service(db_engine, monkeypatch):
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

    monkeypatch.setattr("app.services.dashboard_service.session_scope", mock_session_scope)
    return DashboardService(), session


@pytest.fixture
def db_engine():
    engine = create_engine("sqlite:///:memory:", future=True)
    Base.metadata.create_all(engine)
    yield engine
    engine.dispose()


def _seed_category(session):
    cat = Category(name="Food", type=CategoryType.EXPENSE)
    session.add(cat)
    session.flush()
    return cat.id


def _add_transaction(session, user_id, category_id, amount, tx_type, tx_date):
    tx = Transaction(
        user_id=user_id,
        category_id=category_id,
        amount=Decimal(str(amount)),
        transaction_type=tx_type,
        transaction_date=tx_date,
        payment_method=PaymentMethod.CASH,
    )
    session.add(tx)
    session.flush()
    return tx


def test_empty_metrics(dashboard_service):
    service, _ = dashboard_service
    metrics = service.get_metrics(user_id=1, month=6, year=2026)
    assert metrics.total_balance == Decimal("0")
    assert metrics.monthly_income == Decimal("0")
    assert metrics.monthly_expense == Decimal("0")
    assert metrics.savings == Decimal("0")


def test_metrics_with_transactions(dashboard_service):
    service, session = dashboard_service
    cat_id = _seed_category(session)
    today = date(2026, 6, 14)

    _add_transaction(session, 1, cat_id, 50000, TransactionType.INCOME, today)
    _add_transaction(session, 1, cat_id, 15000, TransactionType.EXPENSE, today)
    _add_transaction(session, 1, cat_id, 10000, TransactionType.INCOME, date(2026, 5, 1))
    session.commit()

    metrics = service.get_metrics(user_id=1, month=6, year=2026)
    assert metrics.total_balance == Decimal("45000")
    assert metrics.monthly_income == Decimal("50000")
    assert metrics.monthly_expense == Decimal("15000")
    assert metrics.savings == Decimal("35000")
    assert metrics.savings_rate == 70.0
