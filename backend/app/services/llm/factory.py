"""Factory for resolving the active LLM provider."""

from __future__ import annotations

from app.core.config import Settings, get_settings
from app.services.llm.base import LLMProvider
from app.services.llm.gemini_provider import GeminiLLMProvider
from app.services.llm.mock_provider import MockLLMProvider


def get_llm_provider(settings: Settings | None = None) -> LLMProvider:
    """Return the configured LLM provider instance."""
    cfg = settings or get_settings()
    if cfg.llm_provider == "gemini":
        return GeminiLLMProvider(cfg)
    return MockLLMProvider()
