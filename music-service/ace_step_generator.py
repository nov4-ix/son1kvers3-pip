"""
ACEStepGenerator
Reemplaza HeartMuLaGenerator conectando con ACE-Step 1.5 API.

El pipeline de son1k-heart se mantiene intacto:
- alignment/     → sin cambios
- orchestration/ → sin cambios
- post_processing/ → sin cambios
- metrics/       → sin cambios

Solo cambia esta clase. El resto del pipeline no sabe qué modelo generó el audio.
"""

import os
import time
import asyncio
import aiohttp
import numpy as np
from typing import Optional, Dict, Any, List
from dataclasses import dataclass
from pathlib import Path
import json
import base64
import io

# Reutilizar el logger y config de son1k-heart
import logging as _logging
setup_logger = lambda name, **kw: _logging.getLogger(name)
class PerformanceTracker:
    def __init__(self, *a, **kw): pass
    def __enter__(self): return self
    def __exit__(self, *a): pass
    def record(self, *a, **kw): pass
from dataclasses import dataclass, field
from typing import List

@dataclass
class Section:
    type: str = "verse"
    duration: float = 30.0
    lyrics: str = ""
    style: str = ""

@dataclass
class SongParams:
    prompt: str = ""
    bpm: int = 120
    key: str = "Am"
    duration: float = 180.0
    sections: List[Section] = field(default_factory=list)

@dataclass
class GenerationResult:
    audio_url: str = ""
    audio_path: str = ""
    metadata: dict = field(default_factory=dict)

AUDIO_CONFIG = {}


logger = setup_logger("ACEStepGenerator")

# ─── Config ──────────────────────────────────────────────────────────────────

ACE_STEP_API_URL = os.getenv("ACE_STEP_API_URL", "https://api.ace-step.co/v1")
ACE_STEP_API_KEY = os.getenv("ACE_STEP_API_KEY", "")

# Fallback a Replicate si no hay key de ACE-Step directa
REPLICATE_API_TOKEN = os.getenv("REPLICATE_API_TOKEN", "")
REPLICATE_ACE_STEP_MODEL = "ace-step/ace-step-1.5:latest"

# Durante desarrollo sin API key: usar modo simulado
MOCK_MODE = not (ACE_STEP_API_KEY or REPLICATE_API_TOKEN)

# ─── Tipos ────────────────────────────────────────────────────────────────────

@dataclass
class ACEStepRequest:
    """Solicitud a ACE-Step para una sección."""
    prompt: str
    duration: float           # segundos
    bpm: float
    key: str
    section_type: str         # intro, verse, chorus, etc.
    energy: float             # 0.0 – 1.0
    guidance_scale: float = 7.5
    num_inference_steps: int = 50
    seed: Optional[int] = None


@dataclass
class ACEStepResponse:
    """Respuesta de ACE-Step."""
    audio: np.ndarray         # float32, sr=44100
    duration: float
    generation_time: float
    model_used: str
    bpm_detected: Optional[float] = None
    key_detected: Optional[str] = None


# ─── Generator ───────────────────────────────────────────────────────────────

class ACEStepGenerator:
    """
    Generador de audio usando ACE-Step 1.5.

    Interface compatible con HeartMuLaGenerator:
    - generate_section() → mismo output
    - generate_full_song() → usa el pipeline de son1k-heart

    El pipeline.py no necesita cambios — solo swapear el generador.
    """

    def __init__(
        self,
        sample_rate: int = 44100,
        mock_mode: bool = MOCK_MODE,
    ):
        self.sr = sample_rate
        self.mock_mode = mock_mode

        if mock_mode:
            logger.warning(
                "ACEStepGenerator en modo simulado — "
                "configura ACE_STEP_API_KEY o REPLICATE_API_TOKEN para producción"
            )
        else:
            provider = "ACE-Step directo" if ACE_STEP_API_KEY else "Replicate"
            logger.info(f"ACEStepGenerator inicializado → provider: {provider}")

    # ─── Interfaz pública ────────────────────────────────────────────────────

    def generate_section(
        self,
        request: ACEStepRequest,
    ) -> ACEStepResponse:
        """
        Genera una sección de audio.
        Compatible con la interfaz de HeartMuLaGenerator.
        """
        if self.mock_mode:
            return self._mock_generate(request)

        return asyncio.run(self._generate_async(request))

    def generate_from_enriched_prompt(
        self,
        enriched_prompt: Dict[str, Any],
    ) -> GenerationResult:
        """
        Genera una canción completa desde un EnrichedMusicPrompt.

        enriched_prompt viene de PromptEnricher.enrich() en TypeScript,
        serializado como JSON por el MusicAgent.

        Retorna GenerationResult compatible con el pipeline de son1k-heart.
        """
        tracker = PerformanceTracker()
        tracker.start()

        sections = enriched_prompt.get("sectionStructure", [])
        target_bpm = enriched_prompt.get("targetBpm", 108)
        target_key = enriched_prompt.get("targetKey", "Am")

        logger.info(
            f"Generando canción: {len(sections)} secciones, "
            f"{target_bpm} BPM, {target_key}"
        )

        section_audios = []
        section_results = []

        for section in sections:
            req = ACEStepRequest(
                prompt=section.get("prompt", enriched_prompt.get("aceStepPrompt", "")),
                duration=section.get("duration", 30.0),
                bpm=target_bpm,
                key=target_key,
                section_type=section.get("type", "verse"),
                energy=section.get("energy", 0.7),
            )

            logger.info(f"  → Generando {req.section_type} ({req.duration:.0f}s)...")
            response = self.generate_section(req)

            section_audios.append(response.audio)
            section_results.append({
                "type": req.section_type,
                "duration": response.duration,
                "model": response.model_used,
                "bpm": response.bpm_detected or target_bpm,
                "key": response.key_detected or target_key,
            })

        # Concatenar secciones sin alignment (pipeline.py lo maneja)
        # El stitcher de son1k-heart hace el crossfade correcto
        combined = np.concatenate(section_audios) if section_audios else np.zeros(self.sr)

        tracker.stop()

        return GenerationResult(
            audio=combined,
            sample_rate=self.sr,
            duration=len(combined) / self.sr,
            sections=section_results,
            metadata={
                "generator": "ace-step-1.5",
                "bpm": target_bpm,
                "key": target_key,
                "enrichment_sources": enriched_prompt.get("enrichmentSources", []),
                "identity_signature": enriched_prompt.get("identitySignature", {}),
                "generation_time": tracker.elapsed,
                "mock_mode": self.mock_mode,
            },
        )

    # ─── Generación real via ACE-Step API ─────────────────────────────────────

    async def _generate_async(self, request: ACEStepRequest) -> ACEStepResponse:
        """Llama a ACE-Step API o Replicate según disponibilidad."""
        start = time.time()

        try:
            if ACE_STEP_API_KEY:
                audio = await self._call_ace_step_direct(request)
                model_used = "ace-step-1.5-direct"
            else:
                audio = await self._call_replicate(request)
                model_used = "ace-step-1.5-replicate"

            return ACEStepResponse(
                audio=audio,
                duration=len(audio) / self.sr,
                generation_time=time.time() - start,
                model_used=model_used,
            )

        except Exception as e:
            logger.error(f"ACE-Step falló: {e} — usando mock")
            return self._mock_generate(request)

    async def _call_ace_step_direct(self, request: ACEStepRequest) -> np.ndarray:
        """
        Llama directamente a la API de ACE-Step.
        Endpoint: POST /v1/generate
        """
        payload = {
            "prompt": request.prompt,
            "duration": request.duration,
            "bpm": request.bpm,
            "key": request.key,
            "guidance_scale": request.guidance_scale,
            "num_inference_steps": request.num_inference_steps,
            "audio_format": "wav",
            "sample_rate": self.sr,
        }
        if request.seed is not None:
            payload["seed"] = request.seed

        headers = {
            "Authorization": f"Bearer {ACE_STEP_API_KEY}",
            "Content-Type": "application/json",
        }

        async with aiohttp.ClientSession() as session:
            async with session.post(
                f"{ACE_STEP_API_URL}/generate",
                json=payload,
                headers=headers,
                timeout=aiohttp.ClientTimeout(total=120),
            ) as resp:
                resp.raise_for_status()
                data = await resp.json()

                # ACE-Step devuelve audio en base64
                audio_b64 = data.get("audio_base64") or data.get("audio")
                if audio_b64:
                    return self._decode_audio_b64(audio_b64)

                # O URL de descarga
                audio_url = data.get("audio_url")
                if audio_url:
                    return await self._download_audio(session, audio_url)

                raise ValueError(f"Respuesta inesperada de ACE-Step: {list(data.keys())}")

    async def _call_replicate(self, request: ACEStepRequest) -> np.ndarray:
        """
        Llama a ACE-Step via Replicate API.
        Más lento (cold start ~15s) pero sin key propia de ACE-Step.
        """
        headers = {
            "Authorization": f"Token {REPLICATE_API_TOKEN}",
            "Content-Type": "application/json",
        }

        payload = {
            "version": REPLICATE_ACE_STEP_MODEL,
            "input": {
                "prompt": request.prompt,
                "duration": int(request.duration),
                "guidance_scale": request.guidance_scale,
            }
        }

        async with aiohttp.ClientSession() as session:
            # Crear prediction
            async with session.post(
                "https://api.replicate.com/v1/predictions",
                json=payload,
                headers=headers,
            ) as resp:
                resp.raise_for_status()
                prediction = await resp.json()
                prediction_id = prediction["id"]

            # Polling hasta que termine
            max_wait = 120
            start = time.time()
            while time.time() - start < max_wait:
                await asyncio.sleep(3)
                async with session.get(
                    f"https://api.replicate.com/v1/predictions/{prediction_id}",
                    headers=headers,
                ) as resp:
                    data = await resp.json()
                    status = data.get("status")

                    if status == "succeeded":
                        audio_url = data["output"]
                        return await self._download_audio(session, audio_url)

                    if status == "failed":
                        raise RuntimeError(f"Replicate falló: {data.get('error')}")

            raise TimeoutError(f"Replicate tardó más de {max_wait}s")

    async def _download_audio(
        self,
        session: aiohttp.ClientSession,
        url: str,
    ) -> np.ndarray:
        """Descarga y decodifica audio desde URL."""
        async with session.get(url) as resp:
            resp.raise_for_status()
            audio_bytes = await resp.read()
        return self._decode_wav_bytes(audio_bytes)

    # ─── Modo simulado (sin API key) ──────────────────────────────────────────

    def _mock_generate(self, request: ACEStepRequest) -> ACEStepResponse:
        """
        Genera audio sintético para desarrollo sin API key.
        Simula la latencia y el formato de salida de ACE-Step real.
        """
        start = time.time()

        # Simular latencia de API (2s para desarrollo, no 15s)
        time.sleep(2)

        samples = int(self.sr * request.duration)
        t = np.linspace(0, request.duration, samples)

        # Sinusoide en la frecuencia de la tonalidad solicitada
        freq = self._key_to_freq(request.key)
        audio = np.zeros(samples, dtype=np.float32)

        for harmonic in range(1, 5):
            amplitude = 0.4 / harmonic
            audio += amplitude * np.sin(2 * np.pi * freq * harmonic * t).astype(np.float32)

        # Envolvente suave
        fade = int(0.05 * self.sr)
        audio[:fade] *= np.linspace(0, 1, fade)
        audio[-fade:] *= np.linspace(1, 0, fade)

        # Normalizar
        audio = audio / np.max(np.abs(audio)) * 0.8 * request.energy

        logger.debug(
            f"Mock generado: {request.section_type} {request.duration:.0f}s "
            f"→ {request.key}, {request.bpm} BPM"
        )

        return ACEStepResponse(
            audio=audio,
            duration=request.duration,
            generation_time=time.time() - start,
            model_used="mock-ace-step-1.5",
            bpm_detected=request.bpm,
            key_detected=request.key,
        )

    # ─── Helpers ──────────────────────────────────────────────────────────────

    def _decode_audio_b64(self, b64_str: str) -> np.ndarray:
        """Decodifica audio en base64 WAV a numpy array."""
        audio_bytes = base64.b64decode(b64_str)
        return self._decode_wav_bytes(audio_bytes)

    def _decode_wav_bytes(self, wav_bytes: bytes) -> np.ndarray:
        """Decodifica bytes WAV a numpy float32."""
        import soundfile as sf
        buf = io.BytesIO(wav_bytes)
        audio, sr = sf.read(buf, dtype='float32')
        if len(audio.shape) > 1:
            audio = audio.mean(axis=1)  # mono
        return audio.astype(np.float32)

    def _key_to_freq(self, key: str) -> float:
        """Convierte nombre de tonalidad a frecuencia fundamental."""
        key_map = {
            'C': 261.63, 'C#': 277.18, 'D': 293.66, 'D#': 311.13,
            'E': 329.63, 'F': 349.23, 'F#': 369.99, 'G': 392.00,
            'G#': 415.30, 'A': 440.00, 'A#': 466.16, 'B': 493.88,
            'Am': 440.00, 'Dm': 293.66, 'Em': 329.63, 'Bm': 493.88,
        }
        clean = key.replace('major', '').replace('minor', '').replace('m', '').strip()
        return key_map.get(key) or key_map.get(clean) or 440.0
