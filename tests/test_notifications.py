"""Tests for notification service and controller."""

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
from app.models.goal import Goal
from app.models.notification import NotificationType
from app.services.notification_service import NotificationService
from app.controllers.notification_controller import NotificationController
from app.services.session_manager import AuthUser


@pytest.fixture
def db_engine():
    engine = create_engine("sqlite:///:memory:", future=True)
    Base.metadata.create_all(engine)
    yield engine
    engine.dispose()


@pytest.fixture
def notification_setup(db_engine, monkeypatch):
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

    for target in (
        "app.services.notification_service.session_scope",
        "app.services.budget_service.session_scope",
        "app.services.goal_service.session_scope",
        "app.services.dashboard_service.session_scope",
        "app.repositories.transaction_repository",
    ):
        if "repositories" in target:
            continue
        monkeypatch.setattr(target, mock_session_scope)

    monkeypatch.setattr(
        "app.services.budget_service.session_scope", mock_session_scope
    )
    monkeypatch.setattr(
        "app.services.goal_service.session_scope", mock_session_scope
    )
    monkeypatch.setattr(
        "app.services.dashboard_service.session_scope", mock_session_scope
    )

    food = Category(name="Food", type=CategoryType.EXPENSE)
    salary = Category(name="Salary", type=CategoryType.INCOME)
    session.add_all([food, salary])
    session.flush()

    budget = Budget(
        category_id=food.id,
        limit_amount=Decimal("5000"),
        month=date.today().month,
        year=date.today().year,
    )
    goal = Goal(
        name="Emergency Fund",
        target_amount=Decimal("10000"),
        current_amount=Decimal("10000"),
        target_date=date(2026, 12, 31),
    )
    session.add_all([budget, goal])
    session.flush()

    session.add(Transaction(
        user_id=1,
        category_id=food.id,
        amount=Decimal("4500"),
        transaction_type=TransactionType.EXPENSE,
        transaction_date=date.today(),
        payment_method=PaymentMethod.CASH,
    ))
    session.add(Transaction(
        user_id=1,
        category_id=salary.id,
        amount=Decimal("50000"),
        transaction_type=TransactionType.INCOME,
        transaction_date=date.today(),
        payment_method=PaymentMethod.CASH,
    ))
    session.commit()

    user = AuthUser(id=1, username="testuser", email="t@test.com")
    service = NotificationService()
    controller = NotificationController(user, service)
    return service, controller, user, session, food.id, budget.id, goal.id


class TestNotificationService:
    def test_budget_alert_created(self, notification_setup):
        service, _, user, _, _, budget_id, _ = notification_setup
        created = service.check_budget_alerts(user)

        assert len(created) == 1
        assert created[0].notification_type == NotificationType.BUDGET_ALERT
        assert "Food" in created[0].message
        assert created[0].reference_key == f"budget:{budget_id}:warning"

    def test_budget_alert_deduplicated(self, notification_setup):
        service, _, user, _, _, _, _ = notification_setup
        first = service.check_budget_alerts(user)
        second = service.check_budget_alerts(user)

        assert len(first) == 1
        assert len(second) == 0

    def test_goal_achievement_created(self, notification_setup):
        service, _, user, _, _, _, goal_id = notification_setup
        created = service.check_goal_achievements(user)

        assert len(created) == 1
        assert created[0].notification_type == NotificationType.GOAL_ACHIEVEMENT
        assert "Emergency Fund" in created[0].message
        assert created[0].reference_key == f"goal:{goal_id}:achieved"

    def test_monthly_summary_created(self, notification_setup):
        service, _, user, _, _, _, _ = notification_setup
        created = service.check_monthly_summary(user)

        assert len(created) == 1
        assert created[0].notification_type == NotificationType.MONTHLY_SUMMARY
        assert "Monthly Summary" in created[0].title

    def test_run_checks_combines_all(self, notification_setup):
        service, _, user, _, _, _, _ = notification_setup
        created = service.run_checks(user)

        assert len(created) == 3
        types = {n.notification_type for n in created}
        assert NotificationType.BUDGET_ALERT in types
        assert NotificationType.GOAL_ACHIEVEMENT in types
        assert NotificationType.MONTHLY_SUMMARY in types

    def test_list_and_mark_read(self, notification_setup):
        service, _, user, _, _, _, _ = notification_setup
        service.run_checks(user)

        notifications = service.list_notifications(user.id)
        assert len(notifications) == 3
        assert service.count_unread(user.id) == 3

        service.mark_read(user.id, notifications[0].id)
        assert service.count_unread(user.id) == 2

        count = service.mark_all_read(user.id)
        assert count == 2
        assert service.count_unread(user.id) == 0


class TestNotificationController:
    def test_run_checks_emits_new_notifications(self, notification_setup):
        _, controller, _, _, _, _, _ = notification_setup
        received = []

        controller.new_notifications.connect(received.extend)
        created = controller.run_checks()

        assert len(created) == 3
        assert len(received) == 3

    def test_unread_count(self, notification_setup):
        _, controller, _, _, _, _, _ = notification_setup
        controller.run_checks()

        assert controller.unread_count() == 3

    def test_mark_read_updates_count(self, notification_setup):
        _, controller, _, _, _, _, _ = notification_setup
        controller.run_checks()
        notification_id = controller.get_recent(limit=1)[0].id

        controller.mark_read(notification_id)
        assert controller.unread_count() == 2
