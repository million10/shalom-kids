from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    bot_token: str = ""
    webhook_url: str = ""
    webhook_secret: str = ""

    database_url: str = "sqlite+aiosqlite:///./leora_kids.db"

    ai_provider: str = "rule_based"
    openai_api_key: str = ""
    openai_model: str = "gpt-4o-mini"

    api_host: str = "0.0.0.0"
    api_port: int = 8000
    api_secret_key: str = "change-me-in-production"
    cors_origins: str = "http://localhost:3000"

    daily_reminder_enabled: bool = True
    quiet_hours_start: int = 21
    quiet_hours_end: int = 7

    app_env: str = "development"
    log_level: str = "INFO"
    auto_seed: bool = False

    @property
    def is_postgres(self) -> bool:
        return self.database_url.startswith("postgres")


@lru_cache
def get_settings() -> Settings:
    return Settings()
