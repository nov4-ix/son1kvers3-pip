"""
Son1kVerse Music Service
Microservicio Python que conecta el backend TypeScript con:
  - ACEStepGenerator (generación por secciones)
  - MusicLabPipeline de son1k-heart (alignment + mastering)

Puerto: 8001
El MusicAgent de TypeScript hace POST /generate y espera JSON de vuelta.
"""

import os
import sys
import time
import asyncio
import tempfile
import numpy as np
from pathlib import Path
from typing import Optional, List, Dict, Any
from dataclasses import dataclass, asdict

from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
import soundfile as sf
import uvicorn

# Agregar son1k-heart al path
SON1K_HEART_PATH = os.getenv("SON1K_HEART_PATH", "./son1k-heart")
sys.path.insert(0, SON1K_HEART_PATH)

# Importar pipeline de son1k-heart
try:
    from pipeline import MusicLabPipeline, PipelineConfig, create_pipeline
    from orchestration.engine import SectionType
    PIPELINE_AVAILABLE = True
except ImportError as e:
    print(f"⚠ son1k-heart no encontrado en {SON1K_HEART_PATH}: {e}")
    print("  Corriendo en modo básico sin pipeline completo")
    PIPELINE_AVAILABLE = False

from ace_step_generator import ACEStepGenerator, ACEStepRequest

# ─── App ──────────────────────────────────────────────────────────────────────

app = FastAPI(
    title="Son1kVerse Music Service",
    description="Generación musical con identidad artística de Pixel",
    version="1.0.0",
)

generator = ACEStepGenerator()

# Pipeline de son1k-heart (si está disponible)
pipeline: Optional['MusicLabPipeline'] = None
if PIPELINE_AVAILABLE:
    pipeline = create_pipeline(
        sr=44100,
        target_lufs=-14.0,
        quality_threshold=65.0,
        verbose=True,
    )

# ─── Schemas ──────────────────────────────────────────────────────────────────

class SectionConfig(BaseModel):
    type: str
    duration: float
    energy: float
    prompt: str

class GenerateRequest(BaseModel):
    aceStepPrompt: str
    targetBpm: float = Field(default=108, ge=60, le=200)
    targetKey: str = Field(default="Am")
    targetDuration: float = Field(default=180, ge=30, le=360)
    sectionStructure: List[SectionConfig] = Field(default=[])
    sessionId: str = Field(default="")

class GenerateResponse(BaseModel):
    success: bool
    audio_url: Optional[str] = None
    duration: Optional[float] = None
    metadata: Optional[Dict[str, Any]] = None
    error: Optional[str] = None

# ─── Storage de audio ─────────────────────────────────────────────────────────

AUDIO_OUTPUT_DIR = Path(os.getenv("AUDIO_OUTPUT_DIR", "./outputs/audio"))
AUDIO_OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

AUDIO_BASE_URL = os.getenv("AUDIO_BASE_URL", "http://localhost:8001/audio")

# ─── Endpoints ────────────────────────────────────────────────────────────────

@app.get("/health")
async def health():
    return {
        "status": "ok",
        "generator": "ace-step-1.5",
        "mock_mode": generator.mock_mode,
        "pipeline_available": PIPELINE_AVAILABLE,
        "son1k_heart_path": SON1K_HEART_PATH,
    }


@app.post("/generate", response_model=GenerateResponse)
async def generate_music(req: GenerateRequest):
    """
    Genera una canción completa desde un EnrichedMusicPrompt.

    Flujo:
    1. Generar cada sección con ACE-Step
    2. Pasar por el pipeline de son1k-heart (alignment + mastering)
    3. Guardar el audio y devolver la URL
    """
    start = time.time()

    try:
        # ─── Modo con pipeline completo de son1k-heart ────────────────────
        if PIPELINE_AVAILABLE and pipeline and req.sectionStructure:
            audio, metadata = await _generate_with_pipeline(req)

        # ─── Modo básico: solo ACE-Step sin pipeline ───────────────────────
        else:
            audio, metadata = await _generate_basic(req)

        if audio is None or len(audio) == 0:
            raise ValueError("Generación produjo audio vacío")

        # ─── Guardar audio ────────────────────────────────────────────────
        filename = f"{req.sessionId or 'track'}_{int(time.time())}.wav"
        output_path = AUDIO_OUTPUT_DIR / filename
        sf.write(str(output_path), audio, 44100, format='WAV', subtype='PCM_24')

        duration = len(audio) / 44100
        audio_url = f"{AUDIO_BASE_URL}/{filename}"

        metadata["total_generation_time"] = time.time() - start
        metadata["output_file"] = filename

        print(f"⬡  Generación completa: {duration:.1f}s audio en {time.time()-start:.1f}s")

        return GenerateResponse(
            success=True,
            audio_url=audio_url,
            duration=duration,
            metadata=metadata,
        )

    except Exception as e:
        print(f"❌ Error en generación: {e}")
        return GenerateResponse(
            success=False,
            error=str(e),
        )


@app.get("/audio/{filename}")
async def serve_audio(filename: str):
    """Sirve archivos de audio generados."""
    from fastapi.responses import FileResponse
    path = AUDIO_OUTPUT_DIR / filename
    if not path.exists():
        raise HTTPException(404, f"Audio no encontrado: {filename}")
    return FileResponse(str(path), media_type="audio/wav")


# ─── Lógica de generación ─────────────────────────────────────────────────────

async def _generate_with_pipeline(
    req: GenerateRequest,
) -> tuple[np.ndarray, Dict[str, Any]]:
    """
    Genera usando ACE-Step por sección + pipeline completo de son1k-heart.

    Esto es la ventaja técnica real:
    - Cada sección tiene su prompt específico (del PromptEnricher)
    - El alignment armónico asegura coherencia entre secciones
    - El mastering aplica los parámetros del perfil del artista
    """
    section_audios = []
    section_metadata = []

    # Generar cada sección con ACE-Step
    for section in req.sectionStructure:
        ace_req = ACEStepRequest(
            prompt=section.prompt,
            duration=section.duration,
            bpm=req.targetBpm,
            key=req.targetKey,
            section_type=section.type,
            energy=section.energy,
        )

        # Correr en thread para no bloquear el event loop
        response = await asyncio.get_event_loop().run_in_executor(
            None,
            generator.generate_section,
            ace_req,
        )

        section_audios.append(response.audio)
        section_metadata.append({
            "type": section.type,
            "duration": response.duration,
            "model": response.model_used,
            "generation_time": response.generation_time,
        })

    if not section_audios:
        raise ValueError("No se generaron secciones")

    # Pasar por el pipeline de son1k-heart
    # Plan manual de secciones (ya las tenemos generadas, solo alignment + mastering)
    pipeline.config.target_bpm = req.targetBpm
    pipeline.config.target_key = req.targetKey

    # Alignment armónico entre secciones
    from alignment import RobustKeyDetector, RobustBPMDetector, create_alignment_engine
    alignment_engine = create_alignment_engine(sr=44100)
    aligned = alignment_engine.align_sections(
        section_audios,
        reference_index=0,
        sr=44100,
    )

    # Stitching con crossfade inteligente
    combined = section_audios[0]
    for audio in aligned[1:]:
        combined = pipeline.stitcher.crossfade_smart(combined, audio, bpm=req.targetBpm)

    # Quality check
    quality_report = pipeline.quality_metrics.assess(combined)

    # Mastering final
    mastered = pipeline.master_audio(combined, target_lufs=-14.0)

    metadata = {
        "generator": "ace-step-1.5 + son1k-heart-pipeline",
        "sections": section_metadata,
        "quality_score": quality_report.overall_score,
        "production_ready": quality_report.production_ready,
        "bpm": req.targetBpm,
        "key": req.targetKey,
        "pipeline_stages": ["generation", "alignment", "stitching", "quality_check", "mastering"],
    }

    if quality_report.issues:
        metadata["quality_issues"] = quality_report.issues

    return mastered, metadata


async def _generate_basic(
    req: GenerateRequest,
) -> tuple[np.ndarray, Dict[str, Any]]:
    """
    Generación básica sin pipeline completo.
    Usa ACE-Step para el track completo en un solo prompt.
    Fallback cuando son1k-heart no está disponible.
    """
    ace_req = ACEStepRequest(
        prompt=req.aceStepPrompt,
        duration=req.targetDuration,
        bpm=req.targetBpm,
        key=req.targetKey,
        section_type="full_track",
        energy=0.8,
    )

    response = await asyncio.get_event_loop().run_in_executor(
        None,
        generator.generate_section,
        ace_req,
    )

    metadata = {
        "generator": "ace-step-1.5-basic",
        "model": response.model_used,
        "generation_time": response.generation_time,
        "bpm": req.targetBpm,
        "key": req.targetKey,
        "note": "Pipeline de son1k-heart no disponible — generación básica",
    }

    return response.audio, metadata


# ─── Main ─────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    port = int(os.getenv("MUSIC_SERVICE_PORT", "8001"))
    print(f"⬡  Son1kVerse Music Service → puerto {port}")
    print(f"   Pipeline son1k-heart: {'✓' if PIPELINE_AVAILABLE else '✗ (modo básico)'}")
    print(f"   ACE-Step: {'mock' if generator.mock_mode else 'real API'}")
    uvicorn.run(app, host="0.0.0.0", port=port)
