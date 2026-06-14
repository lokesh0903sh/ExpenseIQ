"""
Unified AI chat client.

Delegates chat requests to Google Gemini.
"""

from typing import List, Dict, Optional

from app.ai.ai_config import AIConfig
from app.ai.gemini_client import GeminiClient


class AIChatClient:
    """Gemini chat client for the AI Assistant."""

    def __init__(self, config: Optional[AIConfig] = None) -> None:
        self._config = config or AIConfig.from_env()
        self._client = GeminiClient(self._config)

    @property
    def config(self) -> AIConfig:
        return self._config

    @property
    def is_available(self) -> bool:
        return self._config.is_configured

    @property
    def provider_label(self) -> str:
        return self._config.provider_label

    def chat_completion(self, messages: List[Dict[str, str]]) -> str:
        """Send a chat completion to Gemini."""
        return self._client.chat_completion(messages)
