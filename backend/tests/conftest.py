"""Pytest configuration: always force Mock LLM provider so tests never burn API credits."""

from __future__ import annotations

import os

import pytest

from app.core.config import get_settings


@pytest.fixture(autouse=True, scope="session")
def _force_mock_llm_provider():
    os.environ["LLM_PROVIDER"] = "mock"
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()
