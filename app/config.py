"""Application configuration using pydantic-settings."""

from pathlib import Path
from typing import Optional
from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # Database
    database_url: Optional[str] = None

    # LLM
    anthropic_api_key: Optional[str] = None
    openai_api_key: Optional[str] = None
    llm_provider: str = "anthropic"  # "anthropic" or "openai"
    llm_model: str = "claude-sonnet-4-20250514"

    # Google Sheets
    google_sheets_credentials_path: Optional[str] = None

    # Email
    sendgrid_api_key: Optional[str] = None
    from_email: str = "reports@example.com"

    # Slack
    slack_webhook_url: Optional[str] = None

    # Redis
    redis_url: str = "redis://localhost:6379/0"

    # Paths
    reports_output_dir: str = "./generated_reports"
    templates_dir: str = "./templates"

    # Logging
    log_level: str = "INFO"

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"

    @property
    def reports_path(self) -> Path:
        path = Path(self.reports_output_dir)
        path.mkdir(parents=True, exist_ok=True)
        return path

    @property
    def templates_path(self) -> Path:
        return Path(self.templates_dir)


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()
