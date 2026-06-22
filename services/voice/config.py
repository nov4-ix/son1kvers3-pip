import os
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Configuración del Voice Service de SON1KVERS3."""

    # Proveedor de síntesis de voz por defecto
    DEFAULT_VOICE_PROVIDER: str = "elevenlabs"

    # Claves de APIs externas (opcionales, se activan sólo si están presentes)
    ELEVENLABS_API_KEY: str = ""
    HUGGINGFACE_API_KEY: str = ""
    AZURE_TTS_KEY: str = ""
    AZURE_TTS_REGION: str = "eastus"
    RESEMBLE_API_KEY: str = ""

    # Directorios de salida y temporales
    OUTPUT_PATH: str = str(Path(__file__).parent / "outputs")
    TEMP_PATH: str = "/tmp/son1kverse_voice"

    # Límites y comportamiento
    MAX_DURATION_SECONDS: int = 600
    CLONE_SAMPLE_RATE: int = 22050
    LOG_LEVEL: str = "INFO"

    # Puerto del servicio
    PORT: int = 8002

    model_config = SettingsConfigDict(
        env_file=(".env", "../../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()
os.makedirs(settings.OUTPUT_PATH, exist_ok=True)
os.makedirs(settings.TEMP_PATH, exist_ok=True)
