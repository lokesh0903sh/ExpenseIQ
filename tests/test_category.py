"""Tests for category management service and repository."""

from datetime import date
from decimal import Decimal

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.database.base import Base
import app.models  # noqa: F401
from app.models.category import Category, CategoryType
from app.models.transaction import Transaction, TransactionType, PaymentMethod
from app.services.category_service import CategoryService
from app.services.exceptions import (
    DuplicateCategoryError,
    CategoryNotFoundError,
    CategoryInUseError,
    ValidationError,
)


@pytest.fixture
def db_engine():
    engine = create_engine("sqlite:///:memory:", future=True)
    Base.metadata.create_all(engine)
    yield engine
    engine.dispose()


@pytest.fixture
def category_service(db_engine, monkeypatch):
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

    monkeypatch.setattr("app.services.category_service.session_scope", mock_session_scope)
    return CategoryService(), session


class TestCategoryCreate:
    def test_create_category(self, category_service):
        service, _ = category_service
        result = service.create("Groceries", CategoryType.EXPENSE)
        assert result.name == "Groceries"
        assert result.type == CategoryType.EXPENSE
        assert result.id is not None

    def test_create_duplicate_name(self, category_service):
        service, _ = category_service
        service.create("Salary", CategoryType.INCOME)
        with pytest.raises(DuplicateCategoryError):
            service.create("salary", CategoryType.EXPENSE)

    def test_create_empty_name(self, category_service):
        service, _ = category_service
        with pytest.raises(ValidationError):
            service.create("  ", CategoryType.INCOME)


class TestCategoryUpdate:
    def test_update_category(self, category_service):
        service, _ = category_service
        created = service.create("Old Name", CategoryType.EXPENSE)
        updated = service.update(created.id, "New Name", CategoryType.INCOME)
        assert updated.name == "New Name"
        assert updated.type == CategoryType.INCOME

    def test_update_not_found(self, category_service):
        service, _ = category_service
        with pytest.raises(CategoryNotFoundError):
            service.update(999, "Ghost", CategoryType.EXPENSE)


class TestCategoryDelete:
    def test_delete_category(self, category_service):
        service, _ = category_service
        created = service.create("Temp", CategoryType.EXPENSE)
        message = service.delete(created.id)
        assert "deleted" in message.lower()
        with pytest.raises(CategoryNotFoundError):
            service.get_by_id(created.id)

    def test_delete_category_in_use(self, category_service):
        service, session = category_service
        created = service.create("Used", CategoryType.EXPENSE)
        tx = Transaction(
            user_id=1,
            category_id=created.id,
            amount=Decimal("100"),
            transaction_type=TransactionType.EXPENSE,
            transaction_date=date.today(),
            payment_method=PaymentMethod.CASH,
        )
        session.add(tx)
        session.commit()

        with pytest.raises(CategoryInUseError):
            service.delete(created.id)


class TestCategorySearch:
    def test_search_by_name(self, category_service):
        service, _ = category_service
        service.create("Food", CategoryType.EXPENSE)
        service.create("Travel", CategoryType.EXPENSE)
        service.create("Salary", CategoryType.INCOME)

        results = service.search("foo")
        assert len(results) == 1
        assert results[0].name == "Food"

    def test_search_by_type(self, category_service):
        service, _ = category_service
        service.create("Food", CategoryType.EXPENSE)
        service.create("Salary", CategoryType.INCOME)

        income = service.search(category_type=CategoryType.INCOME)
        assert len(income) == 1
        assert income[0].type == CategoryType.INCOME

    def test_get_all(self, category_service):
        service, _ = category_service
        service.create("A", CategoryType.INCOME)
        service.create("B", CategoryType.EXPENSE)
        assert len(service.get_all()) == 2
