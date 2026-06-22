"""
Capa de persistencia del Analytics Service.
Usa SQLite (thread-safe con locking). Migrable a PostgreSQL con pocas lineas.
"""
import json
import sqlite3
import threading
import logging
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional

from config import settings

logger = logging.getLogger(__name__)

CREATE_MUSIC_GENERATIONS = """
CREATE TABLE IF NOT EXISTS music_generations (
    id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL,
    prompt TEXT NOT NULL,
    style TEXT NOT NULL,
    duration REAL NOT NULL,
    tempo INTEGER NOT NULL,
    scale TEXT NOT NULL,
    instruments TEXT NOT NULL,
    mood TEXT NOT NULL,
    ai_enhanced BOOLEAN NOT NULL,
    generation_time REAL NOT NULL,
    success BOOLEAN NOT NULL,
    error_message TEXT,
    timestamp DATETIME NOT NULL,
    ip_address TEXT NOT NULL DEFAULT '',
    user_agent TEXT NOT NULL DEFAULT ''
)
"""

CREATE_USER_SESSIONS = """
CREATE TABLE IF NOT EXISTS user_sessions (
    session_id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL,
    start_time DATETIME NOT NULL,
    end_time DATETIME,
    page_views INTEGER DEFAULT 0,
    music_generations INTEGER DEFAULT 0,
    ai_usage INTEGER DEFAULT 0,
    total_time REAL DEFAULT 0,
    ip_address TEXT NOT NULL DEFAULT '',
    user_agent TEXT NOT NULL DEFAULT ''
)
"""

CREATE_USER_INTERACTIONS = """
CREATE TABLE IF NOT EXISTS user_interactions (
    id TEXT PRIMARY KEY,
    session_id TEXT NOT NULL,
    user_id TEXT NOT NULL,
    action TEXT NOT NULL,
    element TEXT NOT NULL,
    value TEXT,
    timestamp DATETIME NOT NULL,
    metadata TEXT NOT NULL
)
"""


class AnalyticsDB:
    """Thread-safe SQLite para analytics."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(settings.DB_PATH, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self) -> None:
        with self._lock:
            conn = self._connect()
            try:
                conn.execute(CREATE_MUSIC_GENERATIONS)
                conn.execute(CREATE_USER_SESSIONS)
                conn.execute(CREATE_USER_INTERACTIONS)
                conn.commit()
                logger.info("AnalyticsDB inicializada correctamente.")
            finally:
                conn.close()

    # ─── Sessions ────────────────────────────────────────────────────────────

    def upsert_session(
        self,
        session_id: str,
        user_id: str,
        start_time: str,
        end_time: Optional[str],
        page_views: int,
        music_generations: int,
        ai_usage: int,
        total_time: float,
        ip_address: str = "",
        user_agent: str = "",
    ) -> None:
        with self._lock:
            conn = self._connect()
            try:
                conn.execute(
                    """
                    INSERT OR REPLACE INTO user_sessions
                    (session_id, user_id, start_time, end_time, page_views,
                     music_generations, ai_usage, total_time, ip_address, user_agent)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (session_id, user_id, start_time, end_time,
                     page_views, music_generations, ai_usage,
                     total_time, ip_address, user_agent),
                )
                conn.commit()
            finally:
                conn.close()

    # ─── Music Generations ────────────────────────────────────────────────────

    def save_generation(
        self,
        event_id: str,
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
        ip_address: str = "",
        user_agent: str = "",
    ) -> None:
        with self._lock:
            conn = self._connect()
            try:
                conn.execute(
                    """
                    INSERT INTO music_generations
                    (id, user_id, prompt, style, duration, tempo, scale, instruments,
                     mood, ai_enhanced, generation_time, success, error_message,
                     timestamp, ip_address, user_agent)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (event_id, user_id, prompt, style, duration, tempo, scale,
                     json.dumps(instruments), mood, ai_enhanced, generation_time,
                     success, error_message, datetime.now().isoformat(),
                     ip_address, user_agent),
                )
                conn.commit()
            finally:
                conn.close()

    # ─── Interactions ─────────────────────────────────────────────────────────

    def save_interaction(
        self,
        interaction_id: str,
        session_id: str,
        user_id: str,
        action: str,
        element: str,
        value: Optional[str],
        metadata: Dict[str, Any],
    ) -> None:
        with self._lock:
            conn = self._connect()
            try:
                conn.execute(
                    """
                    INSERT INTO user_interactions
                    (id, session_id, user_id, action, element, value, timestamp, metadata)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (interaction_id, session_id, user_id, action, element,
                     value, datetime.now().isoformat(), json.dumps(metadata)),
                )
                conn.commit()
            finally:
                conn.close()

    # ─── Analytics Queries ────────────────────────────────────────────────────

    def get_analytics(self, days: int = 7) -> Dict[str, Any]:
        end = datetime.now()
        start = end - timedelta(days=days)
        with self._lock:
            conn = self._connect()
            try:
                music = conn.execute(
                    """
                    SELECT
                        COUNT(*) AS total,
                        SUM(CASE WHEN success=1 THEN 1 ELSE 0 END) AS ok,
                        SUM(CASE WHEN success=0 THEN 1 ELSE 0 END) AS failed,
                        AVG(duration) AS avg_duration,
                        AVG(generation_time) AS avg_gen_time,
                        SUM(CASE WHEN ai_enhanced=1 THEN 1 ELSE 0 END) AS ai_count
                    FROM music_generations
                    WHERE timestamp BETWEEN ? AND ?
                    """,
                    (start.isoformat(), end.isoformat()),
                ).fetchone()

                sessions = conn.execute(
                    """
                    SELECT COUNT(*) AS total, COUNT(DISTINCT user_id) AS unique_users,
                           AVG(total_time) AS avg_session
                    FROM user_sessions WHERE start_time BETWEEN ? AND ?
                    """,
                    (start.isoformat(), end.isoformat()),
                ).fetchone()

                styles = conn.execute(
                    """
                    SELECT style, COUNT(*) AS n FROM music_generations
                    WHERE timestamp BETWEEN ? AND ? AND success=1
                    GROUP BY style ORDER BY n DESC LIMIT 10
                    """,
                    (start.isoformat(), end.isoformat()),
                ).fetchall()

                return {
                    "music": {
                        "total": music["total"] or 0,
                        "successful": music["ok"] or 0,
                        "failed": music["failed"] or 0,
                        "avg_duration_sec": round(music["avg_duration"] or 0, 2),
                        "avg_gen_time_sec": round(music["avg_gen_time"] or 0, 2),
                        "ai_enhanced_count": music["ai_count"] or 0,
                    },
                    "sessions": {
                        "total": sessions["total"] or 0,
                        "unique_users": sessions["unique_users"] or 0,
                        "avg_duration_sec": round(sessions["avg_session"] or 0, 2),
                    },
                    "top_styles": [
                        {"style": r["style"], "count": r["n"]} for r in styles
                    ],
                }
            finally:
                conn.close()
