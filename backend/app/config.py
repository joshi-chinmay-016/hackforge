"""Application settings loaded from environment variables."""

from functools import lru_cache
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

_ROOT_ENV = Path(__file__).resolve().parents[2] / ".env"


class Settings(BaseSettings):
    """Typed runtime configuration for HackForge."""

    model_config = SettingsConfigDict(
        env_file=(str(_ROOT_ENV), ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "HackForge API"
    app_version: str = "1.0.0"

    google_api_key: str = ""
    tavily_api_key: str = ""

    database_url: str = "sqlite+aiosqlite:///./hackforge.db"
    checkpoint_db_path: str = "./hackforge_checkpoints.db"

    gemini_flash_model: str = "gemini-2.5-flash"
    gemini_pro_model: str = "gemini-2.5-pro"

    cors_origins: list[str] = ["http://localhost:8501", "http://127.0.0.1:8501", "*"]
    rate_limit_validate: str = "10/minute"


@lru_cache
def get_settings() -> Settings:
    """Return cached settings instance."""
    return Settings()
