"""
Google Gemini chat client.

Wraps the google-generativeai SDK for chat completions.
"""

import logging
from typing import List, Dict, Optional

from app.ai.ai_config import AIConfig
from app.services.exceptions import AIConfigurationError, AIRequestError

logger = logging.getLogger(__name__)


class GeminiClient:
    """Thin wrapper around Google Gemini chat completions."""

    def __init__(self, config: Optional[AIConfig] = None) -> None:
        self._config = config or AIConfig.from_env()

    @property
    def is_available(self) -> bool:
        return self._config.is_configured

    def chat_completion(self, messages: List[Dict[str, str]]) -> str:
        """
        Send a chat request and return the assistant reply.

        Converts OpenAI-style messages to Gemini format.
        """
        if not self._config.is_configured:
            raise AIConfigurationError(
                "Gemini is not configured. Set your Gemini API key in Settings."
            )

        try:
            import google.generativeai as genai
        except ImportError as exc:
            raise AIConfigurationError(
                "google-generativeai package is not installed. "
                "Run: pip install google-generativeai"
            ) from exc

        try:
            genai.configure(api_key=self._config.api_key)

            system_instruction = None
            history = []
            last_user_message = None

            for msg in messages:
                role = msg["role"]
                content = msg["content"]
                if role == "system":
                    system_instruction = content
                elif role == "user":
                    if last_user_message is not None:
                        history.append({
                            "role": "user",
                            "parts": [last_user_message],
                        })
                    last_user_message = content
                elif role == "assistant":
                    if last_user_message is not None:
                        history.append({
                            "role": "user",
                            "parts": [last_user_message],
                        })
                        last_user_message = None
                    history.append({
                        "role": "model",
                        "parts": [content],
                    })

            if last_user_message is None:
                raise AIRequestError("No user message provided.")

            model = genai.GenerativeModel(
                self._config.model,
                system_instruction=system_instruction,
            )

            if history:
                chat = model.start_chat(history=history)
                response = chat.send_message(last_user_message)
            else:
                response = model.generate_content(last_user_message)

            text = response.text
            if not text:
                raise AIRequestError("Gemini returned an empty response.")
            return text.strip()
        except (AIConfigurationError, AIRequestError):
            raise
        except Exception as exc:
            logger.exception("Gemini chat completion failed")
            raise AIRequestError(f"Gemini request failed: {exc}") from exc
