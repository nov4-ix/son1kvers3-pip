"""
Recolector de analytics: gestiona sesiones activas y delega persistencia a AnalyticsDB.
"""
import uuid
import threading
import logging
from datetime import datetime
from typing import Dict, Optional, Any, List

from database import AnalyticsDB

logger = logging.getLogger(__name__)


class SessionState:
    __slots__ = (
        "session_id", "user_id", "start_time",
        "page_views", "music_generations", "ai_usage",
        "ip_address", "user_agent",
    )

    def __init__(self, session_id: str, user_id: str, ip: str = "", ua: str = "") -> None:
        self.session_id = session_id
        self.user_id = user_id
        self.start_time = datetime.now()
        self.page_views = 0
        self.music_generations = 0
        self.ai_usage = 0
        self.ip_address = ip
        self.user_agent = ua


class AnalyticsCollector:
    """Gestiona el ciclo de vida de sesiones y eventos de analytics."""

    def __init__(self) -> None:
        self._db = AnalyticsDB()
        self._sessions: Dict[str, SessionState] = {}
        self._lock = threading.Lock()

    def active_session_count(self) -> int:
        return len(self._sessions)

    # ─── Sessions ────────────────────────────────────────────────────────────

    def start_session(self, user_id: str, ip: str = "", ua: str = "") -> str:
        sid = str(uuid.uuid4())
        state = SessionState(sid, user_id, ip, ua)
        with self._lock:
            self._sessions[sid] = state
        self._flush_session(state)
        logger.info(f"Session started: {sid}")
        return sid

    def end_session(self, session_id: str) -> None:
        with self._lock:
            state = self._sessions.pop(session_id, None)
        if state:
            now = datetime.now()
            total = (now - state.start_time).total_seconds()
            self._db.upsert_session(
                state.session_id, state.user_id,
                state.start_time.isoformat(), now.isoformat(),
                state.page_views, state.music_generations,
                state.ai_usage, total,
                state.ip_address, state.user_agent,
            )
            logger.info(f"Session ended: {session_id}")

    def _flush_session(self, state: SessionState, end_time: Optional[str] = None) -> None:
        self._db.upsert_session(
            state.session_id, state.user_id,
            state.start_time.isoformat(), end_time,
            state.page_views, state.music_generations,
            state.ai_usage, 0,
            state.ip_address, state.user_agent,
        )

    # ─── Events ───────────────────────────────────────────────────────────────

    def track_generation(
        self,
        session_id: str,
        user_id: str,
        prompt: str,
        style: str,
        duration: float,
        tempo: int,
        scale: str,
        instruments: List[str],
        mood: str,
        ai_enhanced: bool,
        generation_time: float,
        success: bool,
        error_message: Optional[str],
        ip: str = "",
        ua: str = "",
    ) -> str:
        event_id = str(uuid.uuid4())
        self._db.save_generation(
            event_id, user_id, prompt, style, duration, tempo,
            scale, instruments, mood, ai_enhanced, generation_time,
            success, error_message, ip, ua,
        )
        with self._lock:
            state = self._sessions.get(session_id)
            if state:
                state.music_generations += 1
                if ai_enhanced:
                    state.ai_usage += 1
                self._flush_session(state)
        logger.info(f"Generation tracked: {event_id}")
        return event_id

    def track_interaction(
        self,
        session_id: str,
        user_id: str,
        action: str,
        element: str,
        value: Optional[str],
        metadata: Dict[str, Any],
    ) -> str:
        iid = str(uuid.uuid4())
        self._db.save_interaction(iid, session_id, user_id, action, element, value, metadata)
        with self._lock:
            state = self._sessions.get(session_id)
            if state and action == "page_view":
                state.page_views += 1
                self._flush_session(state)
        logger.info(f"Interaction tracked: {iid}")
        return iid

    def get_analytics(self, days: int = 7) -> dict:
        return self._db.get_analytics(days)
