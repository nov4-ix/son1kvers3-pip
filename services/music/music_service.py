import os
import time
import logging
from typing import Dict, Any
from fastapi import FastAPI, HTTPException, Request, BackgroundTasks
from fastapi.responses import JSONResponse, FileResponse
from fastapi.staticfiles import StaticFiles

from config import settings
from models.request_models import GenerateRequest
from models.response_models import GenerateResponse

from providers.ace_step_provider import AceStepProvider
from providers.musicgen_provider import MusicGenProvider
from providers.stable_audio_provider import StableAudioProvider
from providers.riffusion_provider import RiffusionProvider

from services.provider_registry import provider_registry
from storage.output_storage import OutputStorage
from pipeline.analysis import analyze_audio
from pipeline.mastering import master_audio

import soundfile as sf
import numpy as np

# Configurar logging estructurado básico
logging.basicConfig(
    level=getattr(logging, settings.LOG_LEVEL.upper(), logging.INFO),
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
)
logger = logging.getLogger("music_service")

# Inicializar FastAPI
app = FastAPI(
    title="SON1KVERS3 Music Service",
    description="Microservicio desacoplado de ejecución musical y DSP.",
    version="1.0"
)

# Registrar proveedores en el inicio
provider_registry.register("ace_step", AceStepProvider())
provider_registry.register("musicgen", MusicGenProvider())
provider_registry.register("stable_audio", StableAudioProvider())
provider_registry.register("riffusion", RiffusionProvider())

storage = OutputStorage()

@app.on_event("startup")
async def startup_event():
    """Evento de inicio: inicializa todos los proveedores."""
    logger.info("⬡ Iniciando SON1KVERS3 Music Service...")
    await provider_registry.initialize_all()

@app.on_event("shutdown")
async def shutdown_event():
    """Evento de apagado: cierra recursos de todos los proveedores."""
    logger.info("⬡ Deteniendo SON1KVERS3 Music Service...")
    await provider_registry.shutdown_all()

# Endpoints de la API

@app.get("/health")
async def health():
    """
    Retorna el estado de salud del servicio, el proveedor activo y el estado de conectividad.
    """
    default_provider_name = provider_registry.default_name
    provider_instance = provider_registry.default_provider()
    
    try:
        connected = await provider_instance.health()
    except Exception as e:
        logger.error(f"Error comprobando salud de {default_provider_name}: {e}")
        connected = False
        
    return {
        "status": "ok",
        "provider": default_provider_name,
        "provider_connected": connected,
        "pipeline_available": settings.PIPELINE_ENABLED,
        "version": "1.0"
    }

@app.get("/providers")
async def get_providers():
    """
    Retorna la lista de proveedores disponibles y el proveedor activo por defecto.
    """
    return {
        "default": provider_registry.default_name,
        "available": provider_registry.list()
    }

@app.post("/generate", response_model=GenerateResponse)
async def generate_music(request: GenerateRequest, req_info: Request):
    """
    POST /generate
    Recibe la especificación técnica resuelta, ejecuta la generación con el proveedor
    adecuado, corre el pipeline DSP de son1k-heart si está habilitado y persiste los archivos.
    """
    start_time = time.time()
    
    # 1. Resolver proveedor dinámicamente
    provider_name = request.generation_options.get("provider", provider_registry.default_name)
    try:
        provider = provider_registry.get(provider_name)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
        
    # 2. Preparar almacenamiento
    job_id, job_dir = storage.prepare_directory()
    logger.info(f"Iniciando Job {job_id} con proveedor: '{provider_name}'...")
    
    # 3. Ejecutar generación musical del proveedor
    try:
        provider_res = await provider.generate(request)
    except Exception as e:
        logger.error(f"Error en generación del proveedor '{provider_name}': {e}")
        raise HTTPException(status_code=500, detail=f"Fallo de generación en proveedor: {str(e)}")
        
    temp_audio_path = provider_res.get("temp_audio_path")
    generation_time = provider_res.get("generation_time", 0.0)
    provider_meta = provider_res.get("metadata", {})
    
    # 4. Validar archivo de audio generado
    if not temp_audio_path or not os.path.exists(temp_audio_path):
        raise HTTPException(status_code=500, detail="El proveedor no entregó un archivo de audio válido.")
        
    # 5. Cargar audio y ejecutar análisis + pipeline DSP
    try:
        audio, sample_rate = sf.read(temp_audio_path)
        # Convertir estéreo a formato de filas (canales, muestras) para consistencia si es necesario
        if audio.ndim == 2 and audio.shape[0] > audio.shape[1]:
            audio = audio.T
            
        duration = len(audio) / sample_rate if audio.ndim == 1 else audio.shape[1] / sample_rate
    except Exception as e:
        logger.error(f"Error leyendo el audio generado: {e}")
        raise HTTPException(status_code=500, detail="El audio generado está corrupto o es ilegible.")
        
    analysis_report = {}
    pipeline_report = {}
    mastered_audio = audio.copy()
    
    # 6. Pipeline DSP (son1k-heart)
    if settings.PIPELINE_ENABLED:
        # A) Análisis Tonal y Tempo
        try:
            # Transponer de vuelta si es estéreo y lo requiere el analizador
            audio_for_analysis = audio.T if audio.ndim == 2 else audio
            analysis_report = analyze_audio(audio_for_analysis, sample_rate)
        except Exception as e:
            logger.error(f"Fallo en fase de análisis del pipeline DSP: {e}")
            analysis_report = {"status": "failed", "error": str(e)}
            
        # B) Normalización y Masterización
        try:
            audio_for_mastering = audio.T if audio.ndim == 2 else audio
            mastered_res, master_report = master_audio(
                audio_for_mastering,
                target_lufs=-14.0,
                true_peak_db=-1.0,
                sample_rate=sample_rate
            )
            # Volver a formato de canales
            mastered_audio = mastered_res.T if mastered_res.ndim == 2 else mastered_res
            pipeline_report = master_report
            pipeline_report["status"] = "success"
        except Exception as e:
            # Si el pipeline falla, retornar el audio original sin interrumpir el flujo
            logger.error(f"Fallo en fase de masterización del pipeline DSP: {e}. Usando audio original.")
            mastered_audio = audio.copy()
            pipeline_report = {"status": "failed", "error": str(e)}
    else:
        pipeline_report = {"status": "disabled"}
        analysis_report = {"status": "disabled"}
        
    # 7. Persistir todos los archivos en outputs/UUID/
    saved_paths = storage.save_generation_data(
        job_id=job_id,
        job_dir=job_dir,
        request=request,
        temp_audio_path=temp_audio_path,
        mastered_audio=mastered_audio,
        sample_rate=sample_rate,
        provider_response=provider_meta,
        analysis=analysis_report,
        pipeline_report=pipeline_report,
        duration=duration,
        generation_time=generation_time
    )
    
    # Limpiar audio temporal
    try:
        if os.path.exists(temp_audio_path):
            os.remove(temp_audio_path)
    except Exception as e:
        logger.warning(f"No se pudo eliminar el archivo temporal {temp_audio_path}: {e}")
        
    # 8. Construir URLs de acceso
    base_url = str(req_info.base_url).rstrip("/")
    audio_url = f"{base_url}/audio/{job_id}/original.wav"
    mastered_audio_url = f"{base_url}/audio/{job_id}/mastered.wav"
    
    response = GenerateResponse(
        job_id=job_id,
        status="completed",
        provider=provider_name,
        generation_time=time.time() - start_time,
        duration=duration,
        audio_url=audio_url,
        mastered_audio_url=mastered_audio_url,
        metadata={
            "bpm": analysis_report.get("bpm", request.bpm),
            "key": f"{analysis_report.get('key', 'Unknown')} {analysis_report.get('mode', '')}".strip(),
            "provider_metadata": provider_meta,
            "pipeline_applied": settings.PIPELINE_ENABLED
        }
    )
    
    return response

# Servir estáticamente el directorio de outputs
app.mount("/audio", StaticFiles(directory=settings.OUTPUT_PATH), name="audio")
