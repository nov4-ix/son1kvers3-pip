import os
import json
import shutil
import uuid
import logging
from pathlib import Path
from typing import Dict, Any, Tuple
import soundfile as sf
import numpy as np

from config import settings
from models.request_models import GenerateRequest

logger = logging.getLogger(__name__)

class OutputStorage:
    def __init__(self, base_output_path: str = None):
        self.base_path = Path(base_output_path or settings.OUTPUT_PATH)
        self.base_path.mkdir(parents=True, exist_ok=True)

    def prepare_directory(self) -> Tuple[str, Path]:
        """Genera un UUID único y crea su correspondiente directorio de salida."""
        job_id = str(uuid.uuid4())
        job_dir = self.base_path / job_id
        job_dir.mkdir(parents=True, exist_ok=True)
        return job_id, job_dir

    def save_generation_data(
        self,
        job_id: str,
        job_dir: Path,
        request: GenerateRequest,
        temp_audio_path: str,
        mastered_audio: np.ndarray,
        sample_rate: int,
        provider_response: Dict[str, Any],
        analysis: Dict[str, Any],
        pipeline_report: Dict[str, Any],
        duration: float,
        generation_time: float
    ) -> Dict[str, str]:
        """
        Guarda los 7 archivos requeridos en el directorio de salida outputs/UUID/.
        Devuelve las rutas locales de los archivos guardados.
        """
        try:
            # 1. request.json
            with open(job_dir / "request.json", "w", encoding="utf-8") as f:
                json.dump(request.model_dump(), f, indent=2, ensure_ascii=False)

            # 2. original.wav
            original_dest = job_dir / "original.wav"
            if temp_audio_path and os.path.exists(temp_audio_path):
                shutil.copy(temp_audio_path, original_dest)
            else:
                # Si por alguna razón no hay archivo temporal, crear silencio
                sf.write(str(original_dest), np.zeros(44100), 44100)

            # 3. mastered.wav
            mastered_dest = job_dir / "mastered.wav"
            # Asegurar formato float32 o PCM_24 al escribir
            sf.write(str(mastered_dest), mastered_audio, sample_rate, format='WAV', subtype='PCM_24')

            # 4. provider_response.json
            with open(job_dir / "provider_response.json", "w", encoding="utf-8") as f:
                json.dump(provider_response, f, indent=2, ensure_ascii=False)

            # 5. analysis.json
            with open(job_dir / "analysis.json", "w", encoding="utf-8") as f:
                json.dump(analysis, f, indent=2, ensure_ascii=False)

            # 6. pipeline.json
            with open(job_dir / "pipeline.json", "w", encoding="utf-8") as f:
                json.dump(pipeline_report, f, indent=2, ensure_ascii=False)

            # 7. metadata.json
            metadata = {
                "job_id": job_id,
                "status": "completed",
                "provider": request.generation_options.get("provider", settings.DEFAULT_PROVIDER),
                "generation_time": generation_time,
                "duration": duration,
                "sample_rate": sample_rate,
                "created_at": time_stamp()
            }
            with open(job_dir / "metadata.json", "w", encoding="utf-8") as f:
                json.dump(metadata, f, indent=2, ensure_ascii=False)

            logger.info(f"✓ Generación guardada en almacenamiento: outputs/{job_id}/")
            
            return {
                "original_path": str(original_dest),
                "mastered_path": str(mastered_dest),
                "metadata_path": str(job_dir / "metadata.json")
            }

        except Exception as e:
            logger.error(f"Error guardando datos de generación en almacenamiento: {e}")
            raise

def time_stamp() -> str:
    from datetime import datetime
    return datetime.utcnow().isoformat() + "Z"
