from pydantic import BaseModel, Field
from typing import Optional, Dict, Any


class SynthesizeRequest(BaseModel):
    """Petición de síntesis de voz a partir de texto."""
    text: str = Field(..., min_length=1, max_length=5000, description="Texto a sintetizar.")
    voice_id: Optional[str] = Field(None, description="ID de una voz previamente clonada/registrada.")
    provider: Optional[str] = Field(None, description="Proveedor TTS a usar. Si None, se usa el default.")
    language: str = Field("es", description="Código de idioma ISO 639-1.")
    settings: Dict[str, Any] = Field(default_factory=dict, description="Parámetros adicionales del proveedor.")


class CloneVoiceRequest(BaseModel):
    """Petición para clonar/registrar una voz a partir de una muestra de audio."""
    voice_name: str = Field(..., min_length=2, max_length=100)
    description: Optional[str] = Field(None, max_length=500)
    provider: Optional[str] = Field(None, description="Proveedor TTS donde registrar la voz.")
    metadata: Dict[str, Any] = Field(default_factory=dict)
