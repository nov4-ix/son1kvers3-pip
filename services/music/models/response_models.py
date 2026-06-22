from pydantic import BaseModel, Field
from typing import Dict, Any, Optional

class GenerateResponse(BaseModel):
    job_id: str
    status: str  # e.g., completed, failed, pending
    provider: str
    generation_time: float
    duration: float
    audio_url: str
    mastered_audio_url: Optional[str] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)
