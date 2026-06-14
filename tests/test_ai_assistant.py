"""Tests for AI assistant service, context builder, and local insights."""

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
from app.models.chat_message import MessageRole
from app.services.ai_context_service import AIContextService
from app.services.ai_assistant_service import AIAssistantService
from app.ai.ai_config import AIConfig
from app.ai.chat_client import AIChatClient
from app.ai.gemini_client import GeminiClient
from app.services.session_manager import AuthUser
from app.services.exceptions import ValidationError


@pytest.fixture
def db_engine():
    engine = create_engine("sqlite:///:memory:", future=True)
    Base.metadata.create_all(engine)
    yield engine
    engine.dispose()


@pytest.fixture
def ai_setup(db_engine, monkeypatch):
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

    scopes = [
        "app.services.ai_assistant_service.session_scope",
        "app.services.dashboard_service.session_scope",
        "app.services.analytics_service.session_scope",
        "app.services.budget_service.session_scope",
        "app.services.goal_service.session_scope",
        "app.services.transaction_service.session_scope",
    ]
    for target in scopes:
        monkeypatch.setattr(target, mock_session_scope)

    food = Category(name="Food", type=CategoryType.EXPENSE)
    travel = Category(name="Travel", type=CategoryType.EXPENSE)
    salary = Category(name="Salary", type=CategoryType.INCOME)
    session.add_all([food, travel, salary])
    session.flush()

    today = date.today()
    session.add(Budget(
        category_id=food.id,
        limit_amount=Decimal("5000"),
        month=today.month,
        year=today.year,
    ))
    session.add(Goal(
        name="Vacation",
        target_amount=Decimal("20000"),
        current_amount=Decimal("5000"),
        target_date=date(2026, 12, 31),
    ))
    session.add_all([
        Transaction(
            user_id=1, category_id=salary.id, amount=Decimal("50000"),
            transaction_type=TransactionType.INCOME,
            transaction_date=today,
            payment_method=PaymentMethod.CASH,
            description="Salary",
        ),
        Transaction(
            user_id=1, category_id=food.id, amount=Decimal("8000"),
            transaction_type=TransactionType.EXPENSE,
            transaction_date=today,
            payment_method=PaymentMethod.CASH,
            description="Groceries",
        ),
        Transaction(
            user_id=1, category_id=travel.id, amount=Decimal("3000"),
            transaction_type=TransactionType.EXPENSE,
            transaction_date=today,
            payment_method=PaymentMethod.CASH,
            description="Cab",
        ),
    ])
    session.commit()

    user = AuthUser(id=1, username="testuser", email="t@test.com")
    unconfigured_client = AIChatClient(
        AIConfig(api_key="", model="gemini-2.0-flash")
    )
    context_service = AIContextService()
    assistant_service = AIAssistantService(
        context_service=context_service,
        chat_client=unconfigured_client,
    )
    return context_service, assistant_service, user


class TestAIContextService:
    def test_build_context(self, ai_setup):
        context_service, _, user = ai_setup
        context = context_service.build_context(user)

        assert context.username == "testuser"
        assert "₹" in context.monthly_expense
        assert context.top_category in ("Food", "Travel")
        assert len(context.category_breakdown) >= 1
        assert len(context.recent_transactions) >= 1
        assert "Vacation" in context.goals[0]

    def test_system_prompt_contains_data(self, ai_setup):
        context_service, _, user = ai_setup
        context = context_service.build_context(user)
        prompt = context.to_system_prompt()

        assert "ExpenseIQ AI" in prompt
        assert "testuser" in prompt
        assert "Food" in prompt or "Travel" in prompt


class TestAIAssistantLocalInsights:
    def test_monthly_spending_query(self, ai_setup):
        _, service, user = ai_setup
        conv = service.create_conversation(user.id)
        response = service.send_message(
            user, conv.id, "How much did I spend this month?"
        )

        assert "₹" in response.assistant_message.content
        assert response.user_message.role == MessageRole.USER
        assert not response.used_ai_provider

    def test_highest_category_query(self, ai_setup):
        _, service, user = ai_setup
        conv = service.create_conversation(user.id)
        response = service.send_message(
            user, conv.id, "What is my highest spending category?"
        )

        assert "Food" in response.assistant_message.content
        assert "Highest" in response.assistant_message.content

    def test_savings_suggestions(self, ai_setup):
        _, service, user = ai_setup
        conv = service.create_conversation(user.id)
        response = service.send_message(
            user, conv.id, "Suggest ways to save money."
        )

        assert "Savings" in response.assistant_message.content

    def test_budget_recommendations(self, ai_setup):
        _, service, user = ai_setup
        conv = service.create_conversation(user.id)
        response = service.send_message(
            user, conv.id, "Create monthly budget recommendations."
        )

        assert "Budget" in response.assistant_message.content

    def test_conversation_history(self, ai_setup):
        _, service, user = ai_setup
        conv = service.create_conversation(user.id)
        service.send_message(user, conv.id, "How much did I spend this month?")
        service.send_message(user, conv.id, "What is my highest spending category?")

        messages = service.get_messages(user.id, conv.id)
        assert len(messages) == 4
        assert messages[0].role == MessageRole.USER
        assert messages[1].role == MessageRole.ASSISTANT

    def test_conversation_title_updated(self, ai_setup):
        _, service, user = ai_setup
        conv = service.create_conversation(user.id)
        service.send_message(user, conv.id, "How much did I spend this month?")

        conversations = service.list_conversations(user.id)
        assert conversations[0].title == "How much did I spend this month?"

    def test_empty_message_rejected(self, ai_setup):
        _, service, user = ai_setup
        conv = service.create_conversation(user.id)
        with pytest.raises(ValidationError):
            service.send_message(user, conv.id, "   ")

    def test_delete_conversation(self, ai_setup):
        _, service, user = ai_setup
        conv = service.create_conversation(user.id)
        assert service.delete_conversation(user.id, conv.id)
        assert service.list_conversations(user.id) == []


class TestAIChatClient:
    def test_not_configured(self):
        client = AIChatClient(AIConfig(api_key="", model="gemini-2.0-flash"))
        assert not client.is_available

    def test_gemini_configured(self):
        client = AIChatClient(AIConfig(api_key="gemini-key", model="gemini-2.0-flash"))
        assert client.is_available
        assert client.provider_label == "Gemini"

    def test_gemini_client_not_configured(self):
        client = GeminiClient(AIConfig(api_key="", model="gemini-2.0-flash"))
        assert not client.is_available

    def test_suggested_prompts(self, ai_setup):
        _, service, _ = ai_setup
        prompts = service.suggested_prompts
        assert len(prompts) == 4
        assert any("spend" in p.lower() for p in prompts)
