from pydantic import BaseModel
from typing import Optional, Dict, Any


class SynthesizeResponse(BaseModel):
    """Respuesta de una síntesis de voz exitosa."""
    job_id: str
    status: str  # "completed" | "processing" | "error"
    audio_path: Optional[str] = None
    duration_seconds: Optional[float] = None
    provider_used: str
    metadata: Dict[str, Any] = {}


class CloneVoiceResponse(BaseModel):
    """Respuesta de una operación de clonado de voz."""
    success: bool
    voice_id: Optional[str] = None
    voice_name: str
    provider_used: str
    message: str
    metadata: Dict[str, Any] = {}


class HealthResponse(BaseModel):
    status: str
    provider: str
    provider_connected: bool
    version: str
