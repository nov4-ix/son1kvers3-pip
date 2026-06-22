import os
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    DEFAULT_PROVIDER: str = "ace_step"
    FAL_KEY: str = ""
    OUTPUT_PATH: str = str(Path(__file__).parent / "outputs")
    PIPELINE_ENABLED: bool = True
    MAX_DURATION: int = 360
    TEMP_PATH: str = "/tmp"
    LOG_LEVEL: str = "INFO"

    # Permite leer desde un archivo .env si existe en el mismo directorio o padre
    model_config = SettingsConfigDict(
        env_file=(".env", "../../.env"),
        env_file_encoding="utf-8",
        extra="ignore"
    )

# Asegurar que existan los directorios de salida
settings = Settings()
os.makedirs(settings.OUTPUT_PATH, exist_ok=True)
os.makedirs(settings.TEMP_PATH, exist_ok=True)
