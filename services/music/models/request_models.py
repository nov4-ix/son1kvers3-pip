from pydantic import BaseModel, Field
from typing import Dict, Any, Optional

class GenerateRequest(BaseModel):
    title: str = Field(default="Untitled Track")
    genre: str = Field(default="ambient")
    mood: str = Field(default="neutral")
    bpm: int = Field(default=120, ge=40, le=240)
    duration_s: int = Field(default=180, ge=10, le=600)
    lyrics: Optional[str] = Field(default=None)
    instrumentation: Optional[str] = Field(default=None)
    artist_profile: Dict[str, Any] = Field(default_factory=dict)
    creative_context: Dict[str, Any] = Field(default_factory=dict)
    generation_options: Dict[str, Any] = Field(default_factory=dict)
