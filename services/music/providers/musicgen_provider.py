import time
import asyncio
import numpy as np
import soundfile as sf
from pathlib import Path
from typing import Dict, Any
from providers.base_provider import BaseMusicProvider
from models.request_models import GenerateRequest
from config import settings

class MusicGenProvider(BaseMusicProvider):
    """
    Mock/Stub provider para MusicGen.
    Listo para ser implementado con llamadas a HuggingFace, Replicate o un modelo local.
    """

    async def initialize(self) -> None:
        pass

    async def health(self) -> bool:
        return True

    async def generate(self, request: GenerateRequest) -> Dict[str, Any]:
        start_time = time.time()
        await asyncio.sleep(1.0)
        
        # Generar audio sintético (simulación)
        sample_rate = 32000  # MusicGen suele correr a 32kHz
        duration = request.duration_s
        t = np.linspace(0, duration, int(sample_rate * duration), endpoint=False)
        audio_data = np.sin(2 * np.pi * 330 * t) * 0.4  # Mi (E)
        
        temp_file = Path(settings.TEMP_PATH) / f"musicgen_{int(time.time())}.wav"
        sf.write(str(temp_file), audio_data, sample_rate)
        
        return {
            "temp_audio_path": str(temp_file),
            "generation_time": time.time() - start_time,
            "metadata": {
                "provider": "musicgen_mock",
                "sample_rate": sample_rate
            }
        }

    async def cancel_job(self, job_id: str) -> bool:
        return True

    async def get_job(self, job_id: str) -> Dict[str, Any]:
        return {"job_id": job_id, "status": "completed"}

    async def shutdown(self) -> None:
        pass
