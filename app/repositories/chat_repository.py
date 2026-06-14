"""
Chat conversation and message repositories.
"""

from datetime import datetime, timezone
from typing import List, Optional

from sqlalchemy.orm import Session, joinedload

from app.models.chat_conversation import ChatConversation
from app.models.chat_message import ChatMessage, MessageRole
from app.repositories.base_repository import BaseRepository


class ChatConversationRepository(BaseRepository[ChatConversation]):
    """Repository for chat conversation persistence."""

    def __init__(self, session: Session) -> None:
        super().__init__(session, ChatConversation)

    def list_for_user(self, user_id: int, *, limit: int = 50) -> List[ChatConversation]:
        """Return conversations for a user, most recently updated first."""
        return list(
            self._session.query(ChatConversation)
            .filter(ChatConversation.user_id == user_id)
            .order_by(ChatConversation.updated_at.desc())
            .limit(limit)
            .all()
        )

    def get_for_user(
        self, user_id: int, conversation_id: int
    ) -> Optional[ChatConversation]:
        """Retrieve a conversation with messages for a specific user."""
        return (
            self._session.query(ChatConversation)
            .options(joinedload(ChatConversation.messages))
            .filter(
                ChatConversation.id == conversation_id,
                ChatConversation.user_id == user_id,
            )
            .first()
        )

    def create(self, user_id: int, title: str = "New Chat") -> ChatConversation:
        """Create a new conversation for a user."""
        conversation = ChatConversation(user_id=user_id, title=title)
        return self.add(conversation)

    def update_title(self, conversation: ChatConversation, title: str) -> None:
        """Update conversation title and timestamp."""
        conversation.title = title[:200]
        conversation.updated_at = datetime.now(timezone.utc)
        self._session.flush()

    def touch(self, conversation: ChatConversation) -> None:
        """Bump the updated_at timestamp."""
        conversation.updated_at = datetime.now(timezone.utc)
        self._session.flush()

    def delete_for_user(self, user_id: int, conversation_id: int) -> bool:
        """Delete a conversation belonging to a user."""
        conversation = self.get_for_user(user_id, conversation_id)
        if conversation is None:
            return False
        self.delete(conversation)
        return True


class ChatMessageRepository(BaseRepository[ChatMessage]):
    """Repository for chat message persistence."""

    def __init__(self, session: Session) -> None:
        super().__init__(session, ChatMessage)

    def add_message(
        self,
        conversation_id: int,
        role: MessageRole,
        content: str,
    ) -> ChatMessage:
        """Persist a new chat message."""
        message = ChatMessage(
            conversation_id=conversation_id,
            role=role,
            content=content,
        )
        return self.add(message)

    def list_for_conversation(self, conversation_id: int) -> List[ChatMessage]:
        """Return all messages in a conversation ordered by time."""
        return list(
            self._session.query(ChatMessage)
            .filter(ChatMessage.conversation_id == conversation_id)
            .order_by(ChatMessage.created_at.asc())
            .all()
        )
