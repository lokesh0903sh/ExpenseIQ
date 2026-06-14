"""
Tests for database initialization and model creation.
"""

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.database.base import Base
import app.models  # noqa: F401 — register all models


@pytest.fixture
def db_session():
    """Provide an in-memory SQLite session for testing."""
    engine = create_engine("sqlite:///:memory:", future=True)
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    session = Session()
    yield session
    session.close()


def test_create_user(db_session):
    """Verify User model can be persisted."""
    from app.models.user import User

    user = User(
        username="testuser",
        email="test@example.com",
        password_hash="hashed_password",
    )
    db_session.add(user)
    db_session.commit()

    assert user.id is not None
    assert user.username == "testuser"


def test_create_category(db_session):
    """Verify Category model can be persisted."""
    from app.models.category import Category, CategoryType

    category = Category(name="Food", type=CategoryType.EXPENSE)
    db_session.add(category)
    db_session.commit()

    assert category.id is not None
    assert category.type == CategoryType.EXPENSE


def test_goal_progress_percentage(db_session):
    """Verify Goal progress calculation."""
    from datetime import date
    from decimal import Decimal
    from app.models.goal import Goal

    goal = Goal(
        name="Emergency Fund",
        target_amount=Decimal("10000.00"),
        current_amount=Decimal("2500.00"),
        target_date=date(2026, 12, 31),
    )
    assert goal.progress_percentage == 25.0
