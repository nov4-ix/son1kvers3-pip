"""
Voice Service — SON1KVERS3
Microservicio de síntesis y clonado de voz.
Puerto: 8002
"""
import os
import uuid
import time
import logging
from typing import Optional

from fastapi import FastAPI, HTTPException, UploadFile, File, BackgroundTasks
from fastapi.responses import JSONResponse, FileResponse

from config import settings
from models.request_models import SynthesizeRequest, CloneVoiceRequest
from models.response_models import SynthesizeResponse, CloneVoiceResponse, HealthResponse

from providers.elevenlabs_provider import ElevenLabsProvider
from providers.bark_provider import BarkProvider
from services.provider_registry import provider_registry

logging.basicConfig(
    level=getattr(logging, settings.LOG_LEVEL.upper(), logging.INFO),
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("voice_service")

app = FastAPI(
    title="SON1KVERS3 Voice Service",
    description="Microservicio desacoplado de síntesis y clonado de voz.",
    version="1.0",
)

# Registrar proveedores (fallback en cascada: ElevenLabs → Bark)
provider_registry.register("elevenlabs", ElevenLabsProvider())
provider_registry.register("bark", BarkProvider())


@app.on_event("startup")
async def startup_event():
    logger.info("⬡ Iniciando SON1KVERS3 Voice Service...")
    await provider_registry.initialize_all()


@app.on_event("shutdown")
async def shutdown_event():
    logger.info("⬡ Deteniendo SON1KVERS3 Voice Service...")
    await provider_registry.shutdown_all()


# ─── Health ──────────────────────────────────────────────────────────────────

@app.get("/health", response_model=HealthResponse, tags=["System"])
async def health():
    provider_name = settings.DEFAULT_VOICE_PROVIDER
    provider = provider_registry.get(provider_name)
    connected = await provider.is_connected() if provider else False
    return HealthResponse(
        status="ok",
        provider=provider_name,
        provider_connected=connected,
        version="1.0",
    )


# ─── Síntesis ────────────────────────────────────────────────────────────────

@app.post("/synthesize", response_model=SynthesizeResponse, tags=["Voice"])
async def synthesize(req: SynthesizeRequest):
    """Convierte texto en audio usando el proveedor indicado (o el default)."""
    provider_name = req.provider or settings.DEFAULT_VOICE_PROVIDER
    provider = provider_registry.get(provider_name)

    if not provider:
        # Fallback al primer proveedor disponible
        for name in provider_registry.available_providers():
            p = provider_registry.get(name)
            if p and await p.is_connected():
                provider = p
                provider_name = name
                break

    if not provider or not await provider.is_connected():
        raise HTTPException(status_code=503, detail="No hay proveedores de voz disponibles.")

    job_id = str(uuid.uuid4())
    t0 = time.time()

    try:
        audio_path = await provider.synthesize(
            text=req.text,
            voice_id=req.voice_id,
            language=req.language,
            settings_overrides=req.settings,
        )
    except Exception as e:
        logger.error(f"Error en síntesis [{provider_name}]: {e}")
        raise HTTPException(status_code=500, detail=str(e))

    duration = time.time() - t0

    return SynthesizeResponse(
        job_id=job_id,
        status="completed",
        audio_path=audio_path,
        duration_seconds=round(duration, 2),
        provider_used=provider_name,
    )


@app.get("/audio/{filename}", tags=["Voice"])
async def serve_audio(filename: str):
    """Sirve un archivo de audio generado."""
    path = os.path.join(settings.OUTPUT_PATH, filename)
    if not os.path.isfile(path):
        raise HTTPException(status_code=404, detail="Archivo de audio no encontrado.")
    return FileResponse(path, media_type="audio/mpeg")


# ─── Clonado de voz ──────────────────────────────────────────────────────────

@app.post("/voices/clone", response_model=CloneVoiceResponse, tags=["Voice Cloning"])
async def clone_voice(
    req: CloneVoiceRequest,
    sample: UploadFile = File(..., description="Muestra de audio WAV/MP3 (≥10 seg recomendado)."),
):
    """Registra una nueva voz a partir de una muestra de audio."""
    provider_name = req.provider or settings.DEFAULT_VOICE_PROVIDER
    provider = provider_registry.get(provider_name)

    if not provider:
        raise HTTPException(status_code=503, detail=f"Proveedor '{provider_name}' no encontrado.")

    # Guardar muestra temporal
    sample_path = os.path.join(settings.TEMP_PATH, f"{uuid.uuid4()}_{sample.filename}")
    with open(sample_path, "wb") as f:
        content = await sample.read()
        f.write(content)

    try:
        voice_id = await provider.clone_voice(
            sample_path=sample_path,
            voice_name=req.voice_name,
            metadata=req.metadata,
        )
    except NotImplementedError:
        raise HTTPException(
            status_code=400,
            detail=f"El proveedor '{provider_name}' no soporta clonado de voz.",
        )
    except Exception as e:
        logger.error(f"Error en clonado de voz [{provider_name}]: {e}")
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        os.unlink(sample_path)

    return CloneVoiceResponse(
        success=True,
        voice_id=voice_id,
        voice_name=req.voice_name,
        provider_used=provider_name,
        message="Voz registrada correctamente.",
    )


@app.get("/voices", tags=["Voice Cloning"])
async def list_providers():
    """Lista los proveedores de voz disponibles."""
    return {"providers": provider_registry.available_providers()}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("voice_service:app", host="0.0.0.0", port=settings.PORT, reload=False)
