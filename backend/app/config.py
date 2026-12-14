"""Application configuration loaded from environment variables."""

from functools import lru_cache
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime settings for OpsBridge backend."""

    app_name: str = "OpsBridge API"
    app_version: str = "1.0.0"
    database_url: str = "sqlite:///./opsbridge.db"
    llm_provider: Literal["demo", "openai"] = "demo"
    openai_api_key: str | None = None
    openai_model: str = "gpt-4o-mini"
    cors_origins: list[str] = ["http://localhost:3000", "http://127.0.0.1:3000"]

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def effective_llm_mode(self) -> Literal["demo", "openai"]:
        """Return 'openai' only when explicitly selected and an API key is present."""
        if self.llm_provider == "openai" and self.openai_api_key:
            return "openai"
        return "demo"


@lru_cache
def get_settings() -> Settings:
    """Return cached application settings."""
    return Settings()
