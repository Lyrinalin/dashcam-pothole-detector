"""
Local Storage — SQLite-based offline detection storage.
Хранит детекции локально для последующей синхронизации с сервером.
"""

import json
import sqlite3
import time
from pathlib import Path
from typing import List, Optional


DB_PATH = Path("detections.db")


class LocalStorage:
    """SQLite storage for offline detection buffering."""

    def __init__(self, db_path: str = str(DB_PATH)):
        self.db_path = db_path
        self._conn = sqlite3.connect(db_path, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._create_tables()
        print(f"💾 Local storage: {db_path}")

    def _create_tables(self):
        self._conn.executescript("""
            CREATE TABLE IF NOT EXISTS detections (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp REAL NOT NULL,
                lat REAL,
                lon REAL,
                speed_kmh REAL,
                heading REAL,
                class_id INTEGER NOT NULL,
                class_name TEXT NOT NULL,
                confidence REAL NOT NULL,
                bbox TEXT NOT NULL,
                area_ratio REAL,
                snapshot_path TEXT,
                synced INTEGER DEFAULT 0,
                sync_attempts INTEGER DEFAULT 0,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            );

            CREATE INDEX IF NOT EXISTS idx_synced ON detections(synced);
            CREATE INDEX IF NOT EXISTS idx_timestamp ON detections(timestamp);
        """)
        self._conn.commit()

    def save_detection(
        self,
        detection: dict,
        gps: dict,
        snapshot_path: Optional[str] = None,
    ) -> int:
        """Save a detection to local storage. Returns row ID."""
        cursor = self._conn.execute(
            """
            INSERT INTO detections
                (timestamp, lat, lon, speed_kmh, heading,
                 class_id, class_name, confidence, bbox, area_ratio,
                 snapshot_path)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                time.time(),
                gps.get("lat", 0),
                gps.get("lon", 0),
                gps.get("speed_kmh", 0),
                gps.get("heading", 0),
                detection.get("class_id", 0),
                detection.get("class_name", "unknown"),
                detection.get("confidence", 0),
                json.dumps(detection.get("bbox", [])),
                detection.get("area_ratio", 0),
                snapshot_path,
            ),
        )
        self._conn.commit()
        return cursor.lastrowid

    def get_unsynced(self, limit: int = 50) -> List[dict]:
        """Get unsynced detections for server upload."""
        cursor = self._conn.execute(
            """
            SELECT * FROM detections
            WHERE synced = 0 AND sync_attempts < 5
            ORDER BY timestamp ASC
            LIMIT ?
            """,
            (limit,),
        )
        return [dict(row) for row in cursor.fetchall()]

    def mark_synced(self, ids: List[int]):
        """Mark detections as successfully synced."""
        if not ids:
            return
        placeholders = ",".join("?" * len(ids))
        self._conn.execute(
            f"UPDATE detections SET synced = 1 WHERE id IN ({placeholders})",
            ids,
        )
        self._conn.commit()

    def increment_sync_attempts(self, ids: List[int]):
        """Increment sync attempt counter (for retry backoff)."""
        if not ids:
            return
        placeholders = ",".join("?" * len(ids))
        self._conn.execute(
            f"UPDATE detections SET sync_attempts = sync_attempts + 1 WHERE id IN ({placeholders})",
            ids,
        )
        self._conn.commit()

    def get_stats(self) -> dict:
        """Get storage statistics."""
        cursor = self._conn.execute("""
            SELECT
                COUNT(*) as total,
                SUM(CASE WHEN synced = 0 THEN 1 ELSE 0 END) as pending,
                SUM(CASE WHEN synced = 1 THEN 1 ELSE 0 END) as synced
            FROM detections
        """)
        row = cursor.fetchone()
        return {"total": row[0], "pending": row[1] or 0, "synced": row[2] or 0}

    def cleanup_old(self, days: int = 7):
        """Remove synced detections older than N days."""
        cutoff = time.time() - (days * 86400)
        self._conn.execute(
            "DELETE FROM detections WHERE synced = 1 AND timestamp < ?",
            (cutoff,),
        )
        self._conn.commit()

    def close(self):
        self._conn.close()
