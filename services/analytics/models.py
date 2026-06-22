from pydantic import BaseModel, Field
from typing import Optional, Dict, Any, List
from datetime import datetime


# ─── Requests ────────────────────────────────────────────────────────────────

class StartSessionRequest(BaseModel):
    user_id: str


class EndSessionRequest(BaseModel):
    session_id: str


class TrackGenerationRequest(BaseModel):
    session_id: str
    user_id: str
    prompt: str
    style: str = ""
    duration: float = 0.0
    tempo: int = 120
    scale: str = ""
    instruments: List[str] = Field(default_factory=list)
    mood: str = ""
    ai_enhanced: bool = True
    generation_time: float = 0.0
    success: bool = True
    error_message: Optional[str] = None


class TrackInteractionRequest(BaseModel):
    session_id: str
    user_id: str
    action: str
    element: str
    value: Optional[str] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)


# ─── Responses ───────────────────────────────────────────────────────────────

class SessionResponse(BaseModel):
    success: bool
    session_id: Optional[str] = None
    message: str = ""


class TrackResponse(BaseModel):
    success: bool
    event_id: str


class AnalyticsResponse(BaseModel):
    success: bool
    data: Dict[str, Any]
    period_days: int
    generated_at: str


class HealthResponse(BaseModel):
    status: str
    active_sessions: int
    version: str
    timestamp: str
