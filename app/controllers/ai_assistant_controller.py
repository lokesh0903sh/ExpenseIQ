"""
AI assistant controller (Controller layer).

Coordinates chat operations between the view and service layer.
"""

from typing import List, Optional

from PySide2.QtCore import QObject, QThread, Signal

from app.services.ai_assistant_service import (
    AIAssistantService,
    ChatMessageData,
    ChatResponse,
    ConversationData,
)
from app.services.session_manager import AuthUser
from app.services.exceptions import ValidationError


class ChatWorker(QThread):
    """Background thread for AI chat requests."""

    response_ready = Signal(object)
    error_occurred = Signal(str)

    def __init__(
        self,
        service: AIAssistantService,
        user: AuthUser,
        conversation_id: int,
        message: str,
    ) -> None:
        super().__init__()
        self._service = service
        self._user = user
        self._conversation_id = conversation_id
        self._message = message

    def run(self) -> None:
        try:
            response = self._service.send_message(
                self._user, self._conversation_id, self._message
            )
            self.response_ready.emit(response)
        except ValidationError as exc:
            self.error_occurred.emit(exc.message)
        except Exception as exc:
            self.error_occurred.emit(str(exc))


class AIAssistantController(QObject):
    """
    MVC controller for the AI assistant module.

    Signals:
        conversations_changed: Emitted when conversation list updates.
        messages_changed: Emitted when messages in active conversation change.
        response_received: Emitted when an assistant reply is ready.
        error_occurred: Emitted on chat errors.
    """

    conversations_changed = Signal()
    messages_changed = Signal()
    response_received = Signal(object)
    error_occurred = Signal(str)

    def __init__(
        self,
        user: AuthUser,
        service: AIAssistantService | None = None,
    ) -> None:
        super().__init__()
        self._user = user
        self._service = service or AIAssistantService()
        self._active_conversation_id: int | None = None
        self._worker: ChatWorker | None = None

    @property
    def user(self) -> AuthUser:
        return self._user

    @property
    def active_conversation_id(self) -> int | None:
        return self._active_conversation_id

    @property
    def suggested_prompts(self) -> List[str]:
        return self._service.suggested_prompts

    @property
    def is_ai_available(self) -> bool:
        return self._service.is_ai_available

    @property
    def ai_provider_label(self) -> str:
        return self._service.ai_provider_label

    def list_conversations(self) -> List[ConversationData]:
        return self._service.list_conversations(self._user.id)

    def get_messages(self, conversation_id: int) -> List[ChatMessageData]:
        return self._service.get_messages(self._user.id, conversation_id)

    def start_new_conversation(self) -> ConversationData:
        conversation = self._service.create_conversation(self._user.id)
        self._active_conversation_id = conversation.id
        self.conversations_changed.emit()
        self.messages_changed.emit()
        return conversation

    def select_conversation(self, conversation_id: int) -> None:
        self._active_conversation_id = conversation_id
        self.messages_changed.emit()

    def delete_conversation(self, conversation_id: int) -> bool:
        deleted = self._service.delete_conversation(self._user.id, conversation_id)
        if deleted:
            if self._active_conversation_id == conversation_id:
                self._active_conversation_id = None
            self.conversations_changed.emit()
            self.messages_changed.emit()
        return deleted

    def ensure_active_conversation(self) -> int:
        """Return active conversation ID, creating one if needed."""
        if self._active_conversation_id is not None:
            return self._active_conversation_id
        conversation = self.start_new_conversation()
        return conversation.id

    def send_message(self, message: str) -> None:
        """Send a message asynchronously via background thread."""
        if self._worker and self._worker.isRunning():
            self.error_occurred.emit("Please wait for the current response.")
            return

        conversation_id = self.ensure_active_conversation()
        self._worker = ChatWorker(
            self._service, self._user, conversation_id, message
        )
        self._worker.response_ready.connect(self._on_response_ready)
        self._worker.error_occurred.connect(self.error_occurred.emit)
        self._worker.start()

    def _on_response_ready(self, response: ChatResponse) -> None:
        self.conversations_changed.emit()
        self.messages_changed.emit()
        self.response_received.emit(response)

    def refresh_context(self) -> None:
        """Notify that underlying financial data may have changed."""
        pass
