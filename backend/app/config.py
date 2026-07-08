from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    database_path: Path = Field(default=Path("data/finally.sqlite3"), alias="DATABASE_PATH")
    cors_origins: tuple[str, ...] = ("http://localhost:3200", "http://127.0.0.1:3200")
    market_data_provider: str = Field(default="auto", alias="MARKET_DATA_PROVIDER")
    polygon_api_key: str | None = Field(default=None, alias="POLYGON_API_KEY")
    massive_api_key: str | None = Field(default=None, alias="MASSIVE_API_KEY")
    openrouter_api_key: str | None = Field(default=None, alias="OPENROUTER_API_KEY")
    openrouter_model: str = Field(default="openai/gpt-4o-mini", alias="OPENROUTER_MODEL")
    assistant_provider: str = Field(default="auto", alias="ASSISTANT_PROVIDER")

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


@lru_cache
def get_settings() -> Settings:
    return Settings()
