"""
AI assistant service.

Handles chat conversations, context-aware responses, and local insight fallback.
"""

import logging
import re
from dataclasses import dataclass
from datetime import datetime
from typing import List, Optional

from app.database.session import session_scope
from app.models.chat_message import MessageRole
from app.repositories.chat_repository import (
    ChatConversationRepository,
    ChatMessageRepository,
)
from app.services.ai_context_service import AIContextService, FinancialContext
from app.services.session_manager import AuthUser
from app.ai.chat_client import AIChatClient
from app.services.exceptions import ValidationError, AIConfigurationError, AIRequestError

logger = logging.getLogger(__name__)

SUGGESTED_PROMPTS = [
    "How much did I spend this month?",
    "What is my highest spending category?",
    "Suggest ways to save money.",
    "Create monthly budget recommendations.",
]


@dataclass
class ChatMessageData:
    """Chat message for the UI layer."""

    id: int
    conversation_id: int
    role: MessageRole
    content: str
    created_at: datetime

    @property
    def is_user(self) -> bool:
        return self.role == MessageRole.USER

    @property
    def is_assistant(self) -> bool:
        return self.role == MessageRole.ASSISTANT


@dataclass
class ConversationData:
    """Conversation summary for the UI layer."""

    id: int
    title: str
    updated_at: datetime
    message_count: int


@dataclass
class ChatResponse:
    """Result of sending a chat message."""

    user_message: ChatMessageData
    assistant_message: ChatMessageData
    used_ai_provider: bool


class AIAssistantService:
    """
    Business logic for the AI assistant.

    Persists conversations and generates context-aware responses via
    Google Gemini, with a local fallback when AI is unavailable.
    """

    def __init__(
        self,
        context_service: Optional[AIContextService] = None,
        chat_client: Optional[AIChatClient] = None,
    ) -> None:
        self._context_service = context_service or AIContextService()
        self._chat_client = chat_client or AIChatClient()

    @property
    def suggested_prompts(self) -> List[str]:
        return list(SUGGESTED_PROMPTS)

    @property
    def is_ai_available(self) -> bool:
        return self._chat_client.is_available

    @property
    def ai_provider_label(self) -> str:
        return self._chat_client.provider_label

    def list_conversations(self, user_id: int) -> List[ConversationData]:
        """Return conversation history for a user."""
        with session_scope() as session:
            repo = ChatConversationRepository(session)
            conversations = repo.list_for_user(user_id)
            return [
                ConversationData(
                    id=c.id,
                    title=c.title,
                    updated_at=c.updated_at,
                    message_count=len(c.messages),
                )
                for c in conversations
            ]

    def get_messages(
        self, user_id: int, conversation_id: int
    ) -> List[ChatMessageData]:
        """Return all messages in a conversation."""
        with session_scope() as session:
            conv_repo = ChatConversationRepository(session)
            msg_repo = ChatMessageRepository(session)
            conversation = conv_repo.get_for_user(user_id, conversation_id)
            if conversation is None:
                raise ValidationError("Conversation not found.")
            return [
                self._to_message_data(m)
                for m in msg_repo.list_for_conversation(conversation_id)
            ]

    def create_conversation(self, user_id: int, title: str = "New Chat") -> ConversationData:
        """Start a new conversation."""
        with session_scope() as session:
            repo = ChatConversationRepository(session)
            conversation = repo.create(user_id, title)
            return ConversationData(
                id=conversation.id,
                title=conversation.title,
                updated_at=conversation.updated_at,
                message_count=0,
            )

    def delete_conversation(self, user_id: int, conversation_id: int) -> bool:
        """Delete a conversation and its messages."""
        with session_scope() as session:
            repo = ChatConversationRepository(session)
            return repo.delete_for_user(user_id, conversation_id)

    def send_message(
        self,
        user: AuthUser,
        conversation_id: int,
        content: str,
    ) -> ChatResponse:
        """
        Send a user message and generate an assistant response.

        Uses the configured AI provider when available; falls back to local insights otherwise.
        """
        content = content.strip()
        if not content:
            raise ValidationError("Message cannot be empty.")

        context = self._context_service.build_context(user)
        reply, used_ai = self._generate_reply(user, conversation_id, content, context)

        with session_scope() as session:
            conv_repo = ChatConversationRepository(session)
            msg_repo = ChatMessageRepository(session)

            conversation = conv_repo.get_for_user(user.id, conversation_id)
            if conversation is None:
                raise ValidationError("Conversation not found.")

            user_msg = msg_repo.add_message(
                conversation_id, MessageRole.USER, content
            )
            assistant_msg = msg_repo.add_message(
                conversation_id, MessageRole.ASSISTANT, reply
            )

            if conversation.title == "New Chat":
                conv_repo.update_title(conversation, self._title_from_message(content))
            else:
                conv_repo.touch(conversation)

            return ChatResponse(
                user_message=self._to_message_data(user_msg),
                assistant_message=self._to_message_data(assistant_msg),
                used_ai_provider=used_ai,
            )

    def _generate_reply(
        self,
        user: AuthUser,
        conversation_id: int,
        content: str,
        context: FinancialContext,
    ) -> tuple[str, bool]:
        """Generate a reply using AI or local fallback."""
        if self._chat_client.is_available:
            try:
                return self._generate_ai_reply(
                    user, conversation_id, content, context
                ), True
            except (AIConfigurationError, AIRequestError) as exc:
                logger.warning("AI provider failed, using local fallback: %s", exc)

        return self._generate_local_reply(content, context), False

    def _generate_ai_reply(
        self,
        user: AuthUser,
        conversation_id: int,
        content: str,
        context: FinancialContext,
    ) -> str:
        """Call the configured AI provider with conversation history and financial context."""
        history = self.get_messages(user.id, conversation_id)
        messages = [{"role": "system", "content": context.to_system_prompt()}]

        for msg in history[-10:]:
            if msg.role == MessageRole.SYSTEM:
                continue
            messages.append({
                "role": msg.role.value,
                "content": msg.content,
            })

        messages.append({"role": "user", "content": content})
        return self._chat_client.chat_completion(messages)

    def _generate_local_reply(
        self, query: str, context: FinancialContext
    ) -> str:
        """Generate insights from local data without an AI provider."""
        q = query.lower()

        if self._matches(q, r"highest|top|most|category|categories|spending category"):
            if context.top_category == "N/A":
                return "I don't have enough expense data to identify your top category yet."
            breakdown = "\n".join(f"  • {c}" for c in context.category_breakdown[:5])
            return (
                f"🏆 **Highest Spending Category**\n\n"
                f"Your top category is **{context.top_category}** "
                f"at **{context.top_category_amount}**.\n\n"
                f"**Category Breakdown:**\n{breakdown}"
            )

        if self._matches(q, r"budget|budgets|recommend|allocation|limit"):
            recs = self._build_budget_recommendations(context)
            return f"📋 **Monthly Budget Recommendations**\n\n{recs}"

        if self._matches(q, r"save|saving|savings|reduce|cut|tips|suggest"):
            tips = self._build_savings_tips(context)
            return f"💡 **Personalized Savings Suggestions**\n\n{tips}"

        if self._matches(q, r"spend|spent|expense|expenses|how much"):
            if "month" in q or "this month" in q:
                return (
                    f"📊 **{context.month_label} Spending Summary**\n\n"
                    f"Your total expenses this month are **{context.monthly_expense}**.\n"
                    f"Income: {context.monthly_income}\n"
                    f"Savings: {context.monthly_savings} ({context.savings_rate} rate)\n"
                    f"Current balance: {context.total_balance}"
                )
            return (
                f"📊 **Spending Overview**\n\n"
                f"This month ({context.month_label}): **{context.monthly_expense}**\n"
                f"Last 6 months total: **{context.six_month_expense}**"
            )

        return (
            f"👋 I'm your ExpenseIQ assistant. Here's a quick snapshot for "
            f"**{context.month_label}**:\n\n"
            f"• Expenses: {context.monthly_expense}\n"
            f"• Income: {context.monthly_income}\n"
            f"• Savings: {context.monthly_savings}\n"
            f"• Top category: {context.top_category} ({context.top_category_amount})\n\n"
            f"Try asking:\n"
            f"• How much did I spend this month?\n"
            f"• What is my highest spending category?\n"
            f"• Suggest ways to save money.\n"
            f"• Create monthly budget recommendations."
        )

    def _build_savings_tips(self, context: FinancialContext) -> str:
        tips = []
        if context.monthly_expense != "₹0.00":
            tips.append(
                f"1. **Review {context.top_category}** — your highest spending "
                f"category at {context.top_category_amount}. Look for recurring "
                f"charges you can reduce or eliminate."
            )
        if context.savings_rate != "N/A":
            rate_val = float(context.savings_rate.replace("%", ""))
            if rate_val < 20:
                tips.append(
                    f"2. **Boost your savings rate** — currently {context.savings_rate}. "
                    f"Aim for at least 20% by setting up automatic transfers on payday."
                )
            else:
                tips.append(
                    f"2. **Great savings rate** at {context.savings_rate}! "
                    f"Consider directing extra savings toward your goals."
                )
        if context.budgets:
            over = [b for b in context.budgets if "exceeded" in b.lower() or "80%" in b]
            if over:
                tips.append(
                    "3. **Tighten over-budget categories** — "
                    + ", ".join(b.split(":")[0] for b in over[:3])
                    + " need attention this month."
                )
        else:
            tips.append(
                "3. **Set category budgets** — you don't have budgets yet. "
                "Creating limits helps prevent overspending."
            )
        tips.append(
            "4. **Track weekly** — review transactions every Sunday to catch "
            "unnecessary purchases before they add up."
        )
        if context.goals:
            tips.append(
                f"5. **Stay goal-focused** — you have {len(context.goals)} active "
                f"savings goal(s). Prioritize contributions before discretionary spending."
            )
        return "\n\n".join(tips)

    def _build_budget_recommendations(self, context: FinancialContext) -> str:
        if context.monthly_income == "₹0.00" and not context.category_breakdown:
            return (
                "I need more transaction data to generate budget recommendations. "
                "Add some income and expense transactions first."
            )

        lines = [
            f"Based on your **{context.month_label}** data "
            f"(Income: {context.monthly_income}, Expenses: {context.monthly_expense}):\n"
        ]

        if context.category_breakdown:
            lines.append("**Recommended Category Budgets (50/30/20 inspired):**")
            for i, cat in enumerate(context.category_breakdown[:6], 1):
                name, rest = cat.split(":", 1)
                amount_str = rest.strip().split("(")[0].strip()
                lines.append(f"  {i}. **{name.strip()}**: {amount_str} (maintain or reduce 10%)")

        lines.append(
            f"\n**Savings Target**: Allocate at least 20% of income "
            f"({format_suggested_savings(context.monthly_income)}) to savings."
        )

        if context.budgets:
            lines.append("\n**Current Budget Status:**")
            for b in context.budgets:
                lines.append(f"  • {b}")

        lines.append(
            "\n💡 Start with your top 3 categories and set limits at 90% of "
            "last month's spending to create room for savings."
        )
        return "\n".join(lines)

    @staticmethod
    def _matches(query: str, pattern: str) -> bool:
        return bool(re.search(pattern, query))

    @staticmethod
    def _title_from_message(message: str) -> str:
        title = message.strip()[:60]
        if len(message) > 60:
            title += "..."
        return title or "New Chat"

    @staticmethod
    def _to_message_data(message) -> ChatMessageData:
        return ChatMessageData(
            id=message.id,
            conversation_id=message.conversation_id,
            role=message.role,
            content=message.content,
            created_at=message.created_at,
        )


def format_suggested_savings(income_str: str) -> str:
    """Calculate 20% of formatted income for budget recommendations."""
    try:
        numeric = float(
            income_str.replace("₹", "").replace(",", "").replace("-", "").strip()
        )
        from app.utils.formatters import format_currency
        return format_currency(numeric * 0.20)
    except (ValueError, TypeError):
        return "20% of income"
