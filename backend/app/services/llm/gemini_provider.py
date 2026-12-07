"""Google Gemini LLM provider using the official google-genai async Interactions API."""

from __future__ import annotations

import asyncio
import json
import re
from typing import Any, TypeVar

from pydantic import BaseModel, ValidationError

from app.core.config import Settings
from app.services.llm.base import LLMProvider, LLMProviderError

T = TypeVar("T", bound=BaseModel)


def _extract_json_blob(raw: str) -> str:
    """Strip markdown code fences if a model wraps JSON in ```json ... ```."""
    text = raw.strip()
    fenced = re.search(r"```(?:json)?\s*([\s\S]*?)```", text)
    if fenced:
        return fenced.group(1).strip()
    return text


class GeminiLLMProvider(LLMProvider):
    """Gemini provider backed by google-genai >= 3.5.0 native async Interactions API."""

    provider_name = "gemini"

    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._client: Any = None

    @property
    def is_configured(self) -> bool:
        return bool(self._settings.gemini_api_key.strip())

    def _get_client(self) -> Any:
        if not self.is_configured:
            raise LLMProviderError(
                "GEMINI_API_KEY is not configured. Set GEMINI_API_KEY in backend/.env "
                "or switch LLM_PROVIDER=mock for offline testing."
            )
        if self._client is None:
            from google import genai  # Lazy import so mock/tests stay lightweight

            self._client = genai.Client(api_key=self._settings.gemini_api_key)
        return self._client

    async def _call_interactions_async(
        self,
        *,
        system_instruction: str,
        prompt: str,
        json_schema: dict[str, Any] | None = None,
    ) -> str:
        client = self._get_client()
        candidate_models = [self._settings.gemini_model]
        for fallback in ("gemini-3.1-flash-lite", "gemini-3.5-flash-lite"):
            if fallback not in candidate_models:
                candidate_models.append(fallback)

        last_exc: Exception | None = None
        for model_name in candidate_models:
            kwargs: dict[str, Any] = {
                "model": model_name,
                "system_instruction": system_instruction,
                "input": prompt,
                "store": False,
            }
            if json_schema is not None:
                kwargs["response_format"] = {
                    "type": "text",
                    "mime_type": "application/json",
                    "schema": json_schema,
                }

            try:
                interaction = await asyncio.wait_for(
                    client.aio.interactions.create(**kwargs),
                    timeout=min(self._settings.llm_timeout_seconds, 18.0),
                )
                output = getattr(interaction, "output_text", None)
                if not output:
                    raise LLMProviderError("Gemini returned an empty response.")
                return str(output)
            except asyncio.TimeoutError as exc:
                last_exc = exc
                continue
            except Exception as exc:
                msg = str(exc).lower()
                if any(tok in msg for tok in ("429", "503", "too_many_requests", "rate limit", "service_unavailable", "high demand")):
                    last_exc = exc
                    continue
                raise

        raise LLMProviderError(
            f"Gemini models temporarily unavailable or rate-limited ({last_exc}). Please retry in a moment."
        )

    async def generate_structured(
        self,
        *,
        system_instruction: str,
        prompt: str,
        response_model: type[T],
        task_name: str,
        context: dict[str, Any] | None = None,
    ) -> T:
        schema = response_model.model_json_schema()
        last_error: Exception | None = None
        active_prompt = prompt

        for attempt in range(self._settings.llm_max_retries + 1):
            try:
                raw_text = await self._call_interactions_async(
                    system_instruction=system_instruction,
                    prompt=active_prompt,
                    json_schema=schema,
                )
                cleaned = _extract_json_blob(raw_text)
                parsed = json.loads(cleaned)
                return response_model.model_validate(parsed)
            except (json.JSONDecodeError, ValidationError) as exc:
                last_error = exc
                if attempt < self._settings.llm_max_retries:
                    active_prompt = (
                        f"{prompt}\n\n"
                        f"Your previous JSON failed schema validation with error:\n{exc}\n"
                        "Return ONLY valid JSON strictly matching the required schema."
                    )
                    continue
            except LLMProviderError:
                raise
            except Exception as exc:
                last_error = exc
                if attempt < self._settings.llm_max_retries:
                    await asyncio.sleep(min(1.5 * (attempt + 1), 3.0))
                    continue

        raise LLMProviderError(
            f"Gemini failed during {task_name} after {self._settings.llm_max_retries + 1} attempts: {last_error}"
        )

    async def generate_text(
        self,
        *,
        system_instruction: str,
        prompt: str,
        task_name: str,
        context: dict[str, Any] | None = None,
    ) -> str:
        last_error: Exception | None = None
        for attempt in range(self._settings.llm_max_retries + 1):
            try:
                return await self._call_interactions_async(
                    system_instruction=system_instruction,
                    prompt=prompt,
                    json_schema=None,
                )
            except LLMProviderError:
                raise
            except Exception as exc:
                last_error = exc
                if attempt < self._settings.llm_max_retries:
                    await asyncio.sleep(min(1.5 * (attempt + 1), 3.0))
                    continue

        raise LLMProviderError(f"Gemini failed during {task_name}: {last_error}")
