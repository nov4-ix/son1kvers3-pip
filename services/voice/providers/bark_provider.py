"""
Proveedor local de TTS usando Bark (Suno AI).
Se activa si Bark está instalado localmente. No requiere API key.
"""
import os
import uuid
import logging
from typing import Optional, Dict, Any

from .base_provider import BaseVoiceProvider
from config import settings

logger = logging.getLogger(__name__)


class BarkProvider(BaseVoiceProvider):
    """
    Síntesis de voz local mediante Bark.
    Requiere: pip install bark
    Soporta síntesis multilingüe y sonidos ambientales.
    No soporta clonado de voz nativo.
    """

    def __init__(self) -> None:
        self._bark = None
        self._available = False

    async def initialize(self) -> None:
        try:
            import bark
            from bark import SAMPLE_RATE, generate_audio, preload_models
            preload_models()
            self._bark = bark
            self._SAMPLE_RATE = SAMPLE_RATE
            self._generate_audio = generate_audio
            self._available = True
            logger.info("BarkProvider: modelos Bark cargados correctamente.")
        except ImportError:
            logger.warning("BarkProvider: Bark no está instalado — proveedor desactivado.")
        except Exception as e:
            logger.error(f"BarkProvider: error al inicializar — {e}")

    async def is_connected(self) -> bool:
        return self._available

    async def synthesize(
        self,
        text: str,
        voice_id: Optional[str],
        language: str,
        settings_overrides: Dict[str, Any],
    ) -> str:
        if not self._available:
            raise RuntimeError("BarkProvider no está disponible.")

        import scipy.io.wavfile as wav
        import numpy as np

        # Bark usa prompts de voz como "v2/en_speaker_6"
        voice_preset = voice_id or f"v2/{language}_speaker_0"

        audio_array = self._generate_audio(text, history_prompt=voice_preset)
        out_path = os.path.join(settings.OUTPUT_PATH, f"{uuid.uuid4()}.wav")
        wav.write(out_path, self._SAMPLE_RATE, audio_array)
        logger.info(f"BarkProvider: audio guardado en {out_path}")
        return out_path

    async def shutdown(self) -> None:
        self._available = False
        self._bark = None
