"""
AI provider configuration.

Supports Google Gemini for the AI Assistant.
"""

import os
from dataclasses import dataclass

from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class AIConfig:
    """Immutable Gemini configuration loaded from settings or environment."""

    api_key: str
    model: str = "gemini-2.0-flash"
    max_tokens: int = 1024
    temperature: float = 0.7

    @property
    def is_configured(self) -> bool:
        """Return True when a Gemini API key is available."""
        return bool(self.api_key)

    @property
    def provider_label(self) -> str:
        return "Gemini"

    @classmethod
    def from_env(cls) -> "AIConfig":
        """
        Build configuration from local settings with environment fallbacks.

        Local settings (data/settings.json) take priority over .env values.
        """
        try:
            from app.services.settings_service import get_settings_service
            settings = get_settings_service().settings
            api_key = settings.gemini_api_key or os.getenv("GEMINI_API_KEY", "")
            model = settings.gemini_model or os.getenv("GEMINI_MODEL", "gemini-2.0-flash")
        except Exception:
            api_key = os.getenv("GEMINI_API_KEY", "")
            model = os.getenv("GEMINI_MODEL", "gemini-2.0-flash")

        return cls(
            api_key=api_key,
            model=model,
            max_tokens=int(os.getenv("AI_MAX_TOKENS", "1024")),
            temperature=float(os.getenv("AI_TEMPERATURE", "0.7")),
        )
