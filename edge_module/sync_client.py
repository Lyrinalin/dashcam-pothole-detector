"""
Sync Client — Upload detections to backend API with retry logic.
Синхронизация детекций с сервером, экспоненциальный backoff.
"""

import json
import time
import threading
from pathlib import Path
from typing import Optional

try:
    import requests
except ImportError:
    requests = None

from .local_storage import LocalStorage


class SyncClient:
    """
    Periodically sync local detections to the backend API.
    
    Features:
        - Exponential backoff on failures
        - Batch uploads
        - Snapshot file upload
        - Automatic retry with max attempts
    """

    def __init__(
        self,
        storage: LocalStorage,
        api_url: str = "http://localhost:8000",
        api_key: str = "",
        device_id: str = "dev-001",
        sync_interval: float = 30.0,
        batch_size: int = 20,
    ):
        self.storage = storage
        self.api_url = api_url.rstrip("/")
        self.api_key = api_key
        self.device_id = device_id
        self.sync_interval = sync_interval
        self.batch_size = batch_size

        self._running = False
        self._thread: Optional[threading.Thread] = None
        self._backoff = 1.0
        self._max_backoff = 300.0
        self._consecutive_failures = 0

    @property
    def _headers(self) -> dict:
        h = {"Content-Type": "application/json"}
        if self.api_key:
            h["X-API-Key"] = self.api_key
        return h

    def start(self):
        """Start sync loop in background."""
        if requests is None:
            print("⚠️  requests not installed — sync disabled")
            return

        self._running = True
        self._thread = threading.Thread(target=self._sync_loop, daemon=True)
        self._thread.start()
        print(f"🔄 Sync started (interval={self.sync_interval}s, api={self.api_url})")

    def stop(self):
        self._running = False
        if self._thread:
            self._thread.join(timeout=5)
        print("🔄 Sync stopped")

    def _sync_loop(self):
        while self._running:
            try:
                self._sync_batch()
            except Exception as e:
                print(f"❌ Sync error: {e}")
                self._on_failure()

            sleep_time = self.sync_interval * self._backoff
            waited = 0
            while waited < sleep_time and self._running:
                time.sleep(1)
                waited += 1

    def _sync_batch(self):
        """Upload a batch of unsynced detections."""
        pending = self.storage.get_unsynced(limit=self.batch_size)
        if not pending:
            return

        payload = {
            "device_id": self.device_id,
            "detections": [],
        }

        for det in pending:
            bbox = det.get("bbox", "[]")
            if isinstance(bbox, str):
                bbox = json.loads(bbox)

            payload["detections"].append({
                "timestamp": det["timestamp"],
                "lat": det["lat"],
                "lon": det["lon"],
                "speed_kmh": det.get("speed_kmh", 0),
                "heading": det.get("heading", 0),
                "class_id": det["class_id"],
                "class_name": det["class_name"],
                "confidence": det["confidence"],
                "bbox": bbox,
                "area_ratio": det.get("area_ratio", 0),
            })

        try:
            resp = requests.post(
                f"{self.api_url}/api/v1/detections/batch",
                json=payload,
                headers=self._headers,
                timeout=30,
            )

            if resp.status_code in (200, 201):
                ids = [d["id"] for d in pending]
                self.storage.mark_synced(ids)
                self._on_success()
                print(f"✅ Synced {len(ids)} detections")
            else:
                print(f"⚠️  Sync response {resp.status_code}: {resp.text[:200]}")
                self._on_failure()
                ids = [d["id"] for d in pending]
                self.storage.increment_sync_attempts(ids)

        except requests.exceptions.ConnectionError:
            print("⚠️  Server unreachable — will retry with backoff")
            self._on_failure()
        except requests.exceptions.Timeout:
            print("⚠️  Sync timeout — will retry")
            self._on_failure()

    def _on_success(self):
        self._backoff = 1.0
        self._consecutive_failures = 0

    def _on_failure(self):
        self._consecutive_failures += 1
        self._backoff = min(
            self._max_backoff / self.sync_interval,
            2 ** self._consecutive_failures,
        )

    def force_sync(self):
        """Trigger immediate sync."""
        try:
            self._sync_batch()
        except Exception as e:
            print(f"❌ Force sync error: {e}")
