"""
Temporal Filter — Reduce false positives via multi-frame confirmation.
Дефект подтверждается только если обнаружен в ≥N кадрах из последних M.
"""

import time
from collections import defaultdict
from dataclasses import dataclass, field
from typing import List, Dict


@dataclass
class TrackedObject:
    """A tracked potential detection across frames."""
    class_id: int
    class_name: str
    first_seen: float
    last_seen: float
    hit_count: int = 1
    total_confidence: float = 0.0
    best_confidence: float = 0.0
    best_bbox: tuple = ()
    confirmed: bool = False

    @property
    def avg_confidence(self) -> float:
        return self.total_confidence / self.hit_count if self.hit_count > 0 else 0.0


class TemporalFilter:
    """
    Multi-frame temporal filter for detection confirmation.
    
    A detection is confirmed only if seen in at least `min_hits` frames
    within a `time_window` seconds window.
    
    Parameters:
        min_hits: Minimum number of frames with detection (default=3)
        time_window: Seconds to look back for matches (default=2.0)
        iou_threshold: IoU threshold for matching across frames (default=0.3)
        max_tracked: Maximum tracked objects before cleanup (default=100)
    """

    def __init__(
        self,
        min_hits: int = 3,
        time_window: float = 2.0,
        iou_threshold: float = 0.3,
        max_tracked: int = 100,
    ):
        self.min_hits = min_hits
        self.time_window = time_window
        self.iou_threshold = iou_threshold
        self.max_tracked = max_tracked

        self._tracked: List[TrackedObject] = []
        self._confirmed_ids: set = set()  # avoid duplicate confirmations

    def update(self, detections: list) -> list:
        """
        Process new frame detections.
        
        Args:
            detections: List of Detection objects from the detector.
            
        Returns:
            List of newly confirmed Detection objects.
        """
        now = time.time()
        confirmed = []

        # Clean expired tracks
        self._tracked = [
            t for t in self._tracked
            if now - t.last_seen < self.time_window * 2
        ]

        # Cap tracked objects
        if len(self._tracked) > self.max_tracked:
            self._tracked = sorted(
                self._tracked, key=lambda t: t.last_seen, reverse=True
            )[:self.max_tracked]

        for det in detections:
            matched = False
            for track in self._tracked:
                if track.class_id != det.class_id:
                    continue
                if self._iou(track.best_bbox, det.bbox) < self.iou_threshold:
                    continue

                # Update existing track
                track.hit_count += 1
                track.last_seen = now
                track.total_confidence += det.confidence
                if det.confidence > track.best_confidence:
                    track.best_confidence = det.confidence
                    track.best_bbox = det.bbox

                # Check confirmation threshold
                if (
                    track.hit_count >= self.min_hits
                    and not track.confirmed
                    and id(track) not in self._confirmed_ids
                ):
                    track.confirmed = True
                    self._confirmed_ids.add(id(track))
                    confirmed.append(det)

                matched = True
                break

            if not matched:
                # Start new track
                self._tracked.append(
                    TrackedObject(
                        class_id=det.class_id,
                        class_name=det.class_name,
                        first_seen=now,
                        last_seen=now,
                        hit_count=1,
                        total_confidence=det.confidence,
                        best_confidence=det.confidence,
                        best_bbox=det.bbox,
                    )
                )

        return confirmed

    @staticmethod
    def _iou(box1, box2) -> float:
        if not box1 or not box2:
            return 0.0
        x1 = max(box1[0], box2[0])
        y1 = max(box1[1], box2[1])
        x2 = min(box1[2], box2[2])
        y2 = min(box1[3], box2[3])
        inter = max(0, x2 - x1) * max(0, y2 - y1)
        area1 = (box1[2] - box1[0]) * (box1[3] - box1[1])
        area2 = (box2[2] - box2[0]) * (box2[3] - box2[1])
        union = area1 + area2 - inter
        return inter / union if union > 0 else 0.0

    @property
    def stats(self) -> dict:
        return {
            "active_tracks": len(self._tracked),
            "confirmed_count": len(self._confirmed_ids),
        }

    def reset(self):
        self._tracked.clear()
        self._confirmed_ids.clear()
