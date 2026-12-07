"""Provider-independent LLM service abstraction."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, TypeVar

from pydantic import BaseModel

T = TypeVar("T", bound=BaseModel)


class LLMProviderError(RuntimeError):
    """Raised when an LLM provider fails, times out, or returns invalid output."""


class LLMProvider(ABC):
    """Abstract interface for all LLM backends (Gemini, Mock, future providers)."""

    provider_name: str = "base"

    @property
    @abstractmethod
    def is_configured(self) -> bool:
        """Whether this provider has the credentials/configuration needed to run."""

    @abstractmethod
    async def generate_structured(
        self,
        *,
        system_instruction: str,
        prompt: str,
        response_model: type[T],
        task_name: str,
        context: dict[str, Any] | None = None,
    ) -> T:
        """Generate a schema-constrained JSON response validated against response_model."""

    @abstractmethod
    async def generate_text(
        self,
        *,
        system_instruction: str,
        prompt: str,
        task_name: str,
        context: dict[str, Any] | None = None,
    ) -> str:
        """Generate a plain-text response."""
