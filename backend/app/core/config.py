from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_env: str = "production"
    app_name: str = "SwachhAI Command API"
    app_version: str = "1.0.0"
    database_url: str = "sqlite+aiosqlite:///./swachhai_dev.db"
    sync_database_url: str = "sqlite:///./swachhai_dev.db"
    redis_url: str = "redis://localhost:6379/0"
    model_dir: str = "./artifacts"
    enable_yolo_weights: bool = False
    cors_origins: str = "*"

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


@lru_cache
def get_settings() -> Settings:
    return Settings()
