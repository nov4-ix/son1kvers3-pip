"""
Analytics Service — SON1KVERS3
Microservicio de tracking y métricas creativas.
Puerto: 8003
"""
import logging
from datetime import datetime

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from config import settings
from models import (
    StartSessionRequest, EndSessionRequest,
    TrackGenerationRequest, TrackInteractionRequest,
    SessionResponse, TrackResponse, AnalyticsResponse, HealthResponse,
)
from collector import AnalyticsCollector

logging.basicConfig(
    level=getattr(logging, settings.LOG_LEVEL.upper(), logging.INFO),
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("analytics_service")

app = FastAPI(
    title="SON1KVERS3 Analytics Service",
    description="Tracking de eventos creativos, sesiones y métricas de uso.",
    version="1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.CORS_ORIGINS],
    allow_methods=["*"],
    allow_headers=["*"],
)

collector = AnalyticsCollector()


# ─── Health ──────────────────────────────────────────────────────────────────

@app.get("/health", response_model=HealthResponse, tags=["System"])
async def health():
    return HealthResponse(
        status="ok",
        active_sessions=collector.active_session_count(),
        version="1.0",
        timestamp=datetime.now().isoformat(),
    )


# ─── Sessions ────────────────────────────────────────────────────────────────

@app.post("/session/start", response_model=SessionResponse, tags=["Sessions"])
async def start_session(req: StartSessionRequest, request: Request):
    ip = request.client.host if request.client else ""
    ua = request.headers.get("user-agent", "")
    sid = collector.start_session(req.user_id, ip, ua)
    return SessionResponse(success=True, session_id=sid)


@app.post("/session/end", response_model=SessionResponse, tags=["Sessions"])
async def end_session(req: EndSessionRequest):
    collector.end_session(req.session_id)
    return SessionResponse(success=True, message="Sesión cerrada.")


# ─── Tracking ────────────────────────────────────────────────────────────────

@app.post("/track/generation", response_model=TrackResponse, tags=["Tracking"])
async def track_generation(req: TrackGenerationRequest, request: Request):
    ip = request.client.host if request.client else ""
    ua = request.headers.get("user-agent", "")
    event_id = collector.track_generation(
        session_id=req.session_id,
        user_id=req.user_id,
        prompt=req.prompt,
        style=req.style,
        duration=req.duration,
        tempo=req.tempo,
        scale=req.scale,
        instruments=req.instruments,
        mood=req.mood,
        ai_enhanced=req.ai_enhanced,
        generation_time=req.generation_time,
        success=req.success,
        error_message=req.error_message,
        ip=ip,
        ua=ua,
    )
    return TrackResponse(success=True, event_id=event_id)


@app.post("/track/interaction", response_model=TrackResponse, tags=["Tracking"])
async def track_interaction(req: TrackInteractionRequest):
    iid = collector.track_interaction(
        session_id=req.session_id,
        user_id=req.user_id,
        action=req.action,
        element=req.element,
        value=req.value,
        metadata=req.metadata,
    )
    return TrackResponse(success=True, event_id=iid)


# ─── Analytics ────────────────────────────────────────────────────────────────

@app.get("/analytics", response_model=AnalyticsResponse, tags=["Analytics"])
async def get_analytics(days: int = 7):
    data = collector.get_analytics(days)
    return AnalyticsResponse(
        success=True,
        data=data,
        period_days=days,
        generated_at=datetime.now().isoformat(),
    )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("analytics_service:app", host="0.0.0.0", port=settings.PORT, reload=False)
