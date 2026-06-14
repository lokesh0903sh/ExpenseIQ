"""Tests for savings goal management service."""

from datetime import date
from decimal import Decimal

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.database.base import Base
import app.models  # noqa: F401
from app.services.goal_service import GoalService
from app.services.exceptions import ValidationError, GoalNotFoundError


@pytest.fixture
def db_engine():
    engine = create_engine("sqlite:///:memory:", future=True)
    Base.metadata.create_all(engine)
    yield engine
    engine.dispose()


@pytest.fixture
def goal_service(db_engine, monkeypatch):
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

    monkeypatch.setattr("app.services.goal_service.session_scope", mock_session_scope)
    return GoalService()


class TestGoalCreate:
    def test_create_goal(self, goal_service):
        result = goal_service.create(
            "Emergency Fund", "10000", "2500", date(2026, 12, 31)
        )
        assert result.goal.name == "Emergency Fund"
        assert result.goal.target_amount == Decimal("10000.00")
        assert result.goal.current_amount == Decimal("2500.00")
        assert result.goal.progress_percentage == 25.0
        assert not result.goal.is_completed

    def test_create_already_completed(self, goal_service):
        result = goal_service.create(
            "Laptop Fund", "50000", "50000", date(2026, 6, 30)
        )
        assert result.goal.is_completed
        assert result.goal.progress_percentage == 100.0
        assert result.achievement_message != ""
        assert result.goal.just_achieved

    def test_create_invalid_name(self, goal_service):
        with pytest.raises(ValidationError):
            goal_service.create("", "1000", "0", date(2026, 12, 31))

    def test_create_invalid_target(self, goal_service):
        with pytest.raises(ValidationError):
            goal_service.create("Fund", "-100", "0", date(2026, 12, 31))


class TestGoalProgress:
    def test_progress_calculation(self, goal_service):
        result = goal_service.create(
            "Vacation", "20000", "15000", date(2027, 3, 1)
        )
        assert result.goal.progress_percentage == 75.0
        assert result.goal.remaining == Decimal("5000.00")

    def test_remaining_zero_when_completed(self, goal_service):
        result = goal_service.create(
            "Bonus", "5000", "6000", date(2026, 8, 1)
        )
        assert result.goal.is_completed
        assert result.goal.remaining == Decimal("0.00")


class TestGoalUpdate:
    def test_update_goal(self, goal_service):
        created = goal_service.create(
            "Fund", "10000", "2000", date(2026, 12, 31)
        )
        result = goal_service.update(
            created.goal.id, "Emergency Fund", "10000", "5000", date(2027, 1, 1)
        )
        assert result.goal.name == "Emergency Fund"
        assert result.goal.current_amount == Decimal("5000.00")
        assert result.goal.progress_percentage == 50.0

    def test_achievement_on_update(self, goal_service):
        created = goal_service.create(
            "Car Fund", "30000", "20000", date(2027, 6, 1)
        )
        result = goal_service.update(
            created.goal.id, "Car Fund", "30000", "30000", date(2027, 6, 1)
        )
        assert result.goal.is_completed
        assert result.goal.just_achieved
        assert "Congratulations" in result.achievement_message

    def test_update_not_found(self, goal_service):
        with pytest.raises(GoalNotFoundError):
            goal_service.update(999, "X", "1000", "0", date(2026, 12, 31))


class TestGoalDelete:
    def test_delete_goal(self, goal_service):
        created = goal_service.create(
            "Temp", "1000", "0", date(2026, 12, 31)
        )
        message = goal_service.delete(created.goal.id)
        assert "deleted" in message.lower()

    def test_delete_not_found(self, goal_service):
        with pytest.raises(GoalNotFoundError):
            goal_service.delete(999)


class TestGoalSearch:
    def test_search_by_name(self, goal_service):
        goal_service.create("Emergency Fund", "10000", "0", date(2026, 12, 31))
        goal_service.create("Vacation", "20000", "0", date(2027, 6, 1))
        results = goal_service.get_all("vacation")
        assert len(results) == 1
        assert results[0].name == "Vacation"

    def test_get_completed_goals(self, goal_service):
        goal_service.create("Done", "1000", "1000", date(2026, 6, 1))
        goal_service.create("Pending", "5000", "1000", date(2027, 1, 1))
        all_goals = goal_service.get_all()
        completed = goal_service.get_completed_goals(all_goals)
        assert len(completed) == 1
        assert completed[0].name == "Done"
