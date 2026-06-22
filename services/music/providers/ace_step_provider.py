import os
import time
import asyncio
import httpx
import logging
from typing import Dict, Any, Optional
import soundfile as sf
import numpy as np
from pathlib import Path

from providers.base_provider import BaseMusicProvider
from models.request_models import GenerateRequest
from config import settings

logger = logging.getLogger(__name__)

class AceStepProvider(BaseMusicProvider):
    """
    Implementación del proveedor para fal.ai (ACE-Step / Stable Audio / similar).
    Maneja comunicación HTTP, autenticación, polling y descarga de audio de fal.ai.
    """

    def __init__(self, client: Optional[httpx.AsyncClient] = None):
        self.client = client
        self.fal_key = settings.FAL_KEY
        self.model_id = "fal-ai/stable-audio"  # O fal-ai/ace-step según corresponda
        self.base_url = "https://queue.fal.run"

    async def initialize(self) -> None:
        if not self.client:
            self.client = httpx.AsyncClient(timeout=httpx.Timeout(120.0, connect=10.0))
        
        if not self.fal_key:
            logger.warning("⚠ FAL_KEY no configurado. El proveedor AceStep funcionará en MODO SIMULADO (generando ondas sinoidales).")
        else:
            logger.info("✓ AceStepProvider inicializado correctamente (Conectado a fal.ai).")

    async def health(self) -> bool:
        if not self.fal_key:
            # En modo simulación, siempre está listo
            return True
        
        try:
            # Validar conectividad básica con fal.ai
            headers = {"Authorization": f"Key {self.fal_key}"}
            response = await self.client.get(f"https://rest.alpha.fal.ai/models", headers=headers, timeout=5.0)
            return response.status_code == 200
        except Exception as e:
            logger.error(f"Error en health check de fal.ai: {e}")
            return False

    async def generate(self, request: GenerateRequest) -> Dict[str, Any]:
        start_time = time.time()
        
        # Modo Simulación (si no hay API key)
        if not self.fal_key:
            logger.info("⚡ [AceStep SIMULATION] Generando audio sintético de prueba...")
            await asyncio.sleep(2.0)  # Simular tiempo de procesamiento
            
            # Crear una onda senoidal básica
            sample_rate = 44100
            duration = request.duration_s
            t = np.linspace(0, duration, int(sample_rate * duration), endpoint=False)
            
            # Onda portadora modulada para sonar más "musical"
            carrier = np.sin(2 * np.pi * 220 * t)  # La
            modulation = np.sin(2 * np.pi * 2 * t) * 0.25 + 0.75
            audio_data = carrier * modulation * 0.5
            
            temp_dir = Path(settings.TEMP_PATH)
            temp_file = temp_dir / f"simulated_{int(time.time())}.wav"
            sf.write(str(temp_file), audio_data, sample_rate)
            
            generation_time = time.time() - start_time
            return {
                "temp_audio_path": str(temp_file),
                "generation_time": generation_time,
                "metadata": {
                    "mode": "simulation",
                    "model": self.model_id,
                    "prompt_used": f"{request.genre}, {request.mood}, {request.instrumentation or ''}"
                }
            }

        # Modo Real (Llamada a fal.ai)
        logger.info(f"🚀 Enviando solicitud de generación a fal.ai ({self.model_id})...")
        headers = {
            "Authorization": f"Key {self.fal_key}",
            "Content-Type": "application/json"
        }
        
        # Adaptar parámetros de especificación de Pixel a los esperados por fal.ai
        prompt = f"{request.genre}, {request.mood}. {request.instrumentation or ''} {request.lyrics or ''}"
        payload = {
            "prompt": prompt,
            "seconds_total": request.duration_s,
        }
        
        # Intentar llamar al servicio de colas de fal.ai
        try:
            # 1. Encolar trabajo
            url = f"{self.base_url}/{self.model_id}"
            response = await self.client.post(url, json=payload, headers=headers)
            
            if response.status_code not in (200, 201, 202):
                raise Exception(f"Error al encolar en fal.ai ({response.status_code}): {response.text}")
            
            res_data = response.json()
            request_id = res_data.get("request_id")
            status_url = res_data.get("status_url")
            
            if not request_id or not status_url:
                # Si es síncrono o retorna directo
                if "audio" in res_data and "url" in res_data["audio"]:
                    audio_url = res_data["audio"]["url"]
                    return await self._download_and_complete(audio_url, start_time, res_data)
                raise Exception(f"Respuesta inesperada de fal.ai: {res_data}")

            # 2. Polling de la cola
            logger.info(f"⏳ Trabajo encolado en fal.ai. Request ID: {request_id}. Esperando respuesta...")
            poll_interval = 2.0
            max_polls = 120  # 4 minutos máx
            
            for _ in range(max_polls):
                await asyncio.sleep(poll_interval)
                status_res = await self.client.get(status_url, headers=headers)
                
                if status_res.status_code != 200:
                    logger.warning(f"Error consultando estado ({status_res.status_code}). Reintentando...")
                    continue
                
                status_data = status_res.json()
                status = status_data.get("status")
                
                if status == "COMPLETED":
                    # Obtener los resultados del endpoint de respuesta
                    response_url = res_data.get("response_url")
                    if response_url:
                        result_res = await self.client.get(response_url, headers=headers)
                        result_data = result_res.json()
                    else:
                        result_data = status_data
                    
                    audio_url = result_data.get("audio", {}).get("url") or result_data.get("url")
                    if not audio_url:
                        raise Exception(f"No se encontró URL de audio en la respuesta de fal.ai: {result_data}")
                    
                    return await self._download_and_complete(audio_url, start_time, result_data)
                
                elif status == "FAILED":
                    raise Exception(f"El trabajo en fal.ai falló: {status_data.get('error', 'unknown error')}")
                
                # Exponencial backoff suave
                poll_interval = min(poll_interval * 1.1, 8.0)
                
            raise Exception("Timeout esperando la generación musical en fal.ai.")
            
        except Exception as e:
            logger.error(f"Fallo en la comunicación con fal.ai: {e}")
            raise

    async def _download_and_complete(self, audio_url: str, start_time: float, provider_res: Dict[str, Any]) -> Dict[str, Any]:
        logger.info(f"📥 Descargando archivo de audio desde: {audio_url}")
        
        temp_dir = Path(settings.TEMP_PATH)
        temp_file = temp_dir / f"fal_{int(time.time())}.wav"
        
        async with self.client.stream("GET", audio_url) as response:
            if response.status_code != 200:
                raise Exception(f"Error al descargar audio ({response.status_code})")
            
            with open(temp_file, "wb") as f:
                async for chunk in response.iter_bytes(chunk_size=8192):
                    f.write(chunk)
                    
        generation_time = time.time() - start_time
        return {
            "temp_audio_path": str(temp_file),
            "generation_time": generation_time,
            "metadata": {
                "mode": "live",
                "model": self.model_id,
                "provider_response": provider_res
            }
        }

    async def cancel_job(self, job_id: str) -> bool:
        # fal.ai no tiene un endpoint de cancelación trivial expuesto en la API estándar
        logger.info(f"Cancelación del job {job_id} solicitada (sin efecto en fal.ai queue).")
        return True

    async def get_job(self, job_id: str) -> Dict[str, Any]:
        return {"job_id": job_id, "status": "unknown"}

    async def shutdown(self) -> None:
        if self.client:
            await self.client.aclose()
            self.client = None
            logger.info("✓ Conexiones de AceStepProvider cerradas.")
