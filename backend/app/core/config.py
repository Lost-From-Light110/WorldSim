"""Application configuration loaded from environment variables."""

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Central configuration for WorldSim backend."""

    model_config = SettingsConfigDict(
        env_file=(
            Path(__file__).resolve().parents[2] / ".env",
            Path(__file__).resolve().parents[3] / ".env",
        ),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "WorldSim"
    app_version: str = "0.1.0"

    # LLM settings
    llm_provider: Literal["mock", "gemini"] = "mock"
    gemini_api_key: str = ""
    gemini_model: str = "gemini-3.1-flash-lite"
    llm_timeout_seconds: float = 45.0
    llm_max_retries: int = 2

    # Database
    database_url: str = "sqlite:///./worldsim.db"

    # CORS
    frontend_origin: str = "http://localhost:5173"

    # Safety & complexity limits
    max_prompt_length: int = 4000
    max_entities_per_world: int = 16
    max_memory_items_per_agent: int = 12


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached application settings."""
    return Settings()
