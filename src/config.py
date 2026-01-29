"""Configuration management for DC-Intel."""

import base64
import json
from functools import lru_cache
from typing import Optional

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )

    # ---- AI Configuration ----
    gemini_api_key: str

    # ---- Notification: Slack ----
    slack_webhook_url: str

    # ---- Notification: Email ----
    resend_api_key: str
    notification_email: str

    # ---- Reddit API ----
    reddit_client_id: Optional[str] = None
    reddit_client_secret: Optional[str] = None
    reddit_user_agent: str = "DC-Intel/1.0"

    # ---- Google Docs API ----
    google_credentials_base64: Optional[str] = None
    google_docs_folder_id: Optional[str] = None

    # ---- Database ----
    database_url: str = "sqlite+aiosqlite:///./dc_intel.db"

    # ---- Redis ----
    redis_url: str = "redis://localhost:6379/0"

    # ---- Scraping Configuration ----
    scrape_interval_hours: int = 12
    min_members: int = 500
    max_members: int = 50000

    # ---- Lead Scoring ----
    hot_lead_threshold: int = 80
    warm_lead_threshold: int = 60

    @property
    def google_credentials(self) -> Optional[dict]:
        """Decode Google credentials from base64."""
        if self.google_credentials_base64:
            try:
                decoded = base64.b64decode(self.google_credentials_base64)
                return json.loads(decoded)
            except Exception:
                return None
        return None

    @property
    def reddit_enabled(self) -> bool:
        """Check if Reddit API is configured."""
        return bool(self.reddit_client_id and self.reddit_client_secret)

    @property
    def google_docs_enabled(self) -> bool:
        """Check if Google Docs is configured."""
        return bool(self.google_credentials_base64 and self.google_docs_folder_id)


@lru_cache
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()
