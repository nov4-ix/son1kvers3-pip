"""
Proveedor ElevenLabs para síntesis y clonado de voz.
Usa la API HTTP de ElevenLabs si la clave está presente.
"""
import os
import uuid
import logging
from typing import Optional, Dict, Any

import httpx

from .base_provider import BaseVoiceProvider
from config import settings

logger = logging.getLogger(__name__)

ELEVENLABS_API_BASE = "https://api.elevenlabs.io/v1"
DEFAULT_VOICE_ID = "21m00Tcm4TlvDq8ikWAM"  # Rachel (demo pública)


class ElevenLabsProvider(BaseVoiceProvider):
    """Síntesis TTS y clonado de voz a través de ElevenLabs API."""

    def __init__(self) -> None:
        self._api_key = settings.ELEVENLABS_API_KEY
        self._client: Optional[httpx.AsyncClient] = None
        self._available = False

    async def initialize(self) -> None:
        if not self._api_key:
            logger.warning("ElevenLabsProvider: sin API key — proveedor desactivado.")
            return
        self._client = httpx.AsyncClient(
            base_url=ELEVENLABS_API_BASE,
            headers={"xi-api-key": self._api_key},
            timeout=60.0,
        )
        self._available = await self.is_connected()
        if self._available:
            logger.info("ElevenLabsProvider inicializado correctamente.")
        else:
            logger.warning("ElevenLabsProvider: no se pudo verificar la conexión.")

    async def is_connected(self) -> bool:
        if not self._client:
            return False
        try:
            resp = await self._client.get("/user")
            return resp.status_code == 200
        except Exception:
            return False

    async def synthesize(
        self,
        text: str,
        voice_id: Optional[str],
        language: str,
        settings_overrides: Dict[str, Any],
    ) -> str:
        if not self._client or not self._available:
            raise RuntimeError("ElevenLabsProvider no está disponible.")

        vid = voice_id or DEFAULT_VOICE_ID
        payload = {
            "text": text,
            "model_id": settings_overrides.get("model_id", "eleven_multilingual_v2"),
            "voice_settings": {
                "stability": settings_overrides.get("stability", 0.5),
                "similarity_boost": settings_overrides.get("similarity_boost", 0.75),
            },
        }

        resp = await self._client.post(
            f"/text-to-speech/{vid}",
            json=payload,
            headers={"Accept": "audio/mpeg"},
        )
        resp.raise_for_status()

        out_path = os.path.join(settings.OUTPUT_PATH, f"{uuid.uuid4()}.mp3")
        with open(out_path, "wb") as f:
            f.write(resp.content)

        logger.info(f"ElevenLabsProvider: audio guardado en {out_path}")
        return out_path

    async def clone_voice(
        self,
        sample_path: str,
        voice_name: str,
        metadata: Dict[str, Any],
    ) -> str:
        if not self._client or not self._available:
            raise RuntimeError("ElevenLabsProvider no está disponible.")

        with open(sample_path, "rb") as f:
            files = {"files": (os.path.basename(sample_path), f, "audio/mpeg")}
            data = {"name": voice_name, "description": metadata.get("description", "")}
            resp = await self._client.post("/voices/add", data=data, files=files)
            resp.raise_for_status()

        voice_id = resp.json().get("voice_id", "")
        logger.info(f"ElevenLabsProvider: voz clonada — id={voice_id}")
        return voice_id

    async def shutdown(self) -> None:
        if self._client:
            await self._client.aclose()
