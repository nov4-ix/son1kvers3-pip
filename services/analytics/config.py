import os
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Configuración del Analytics Service de SON1KVERS3."""

    DB_PATH: str = str(Path(__file__).parent / "analytics.db")
    LOG_LEVEL: str = "INFO"
    PORT: int = 8003
    CORS_ORIGINS: str = "*"

    model_config = SettingsConfigDict(
        env_file=(".env", "../../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()
