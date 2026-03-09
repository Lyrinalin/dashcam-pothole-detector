"""
Edge Module — Main Entry Point
Основной цикл: захват видео → детекция → фильтрация → сохранение → синхронизация.

Usage:
    python main.py
    python main.py --source 0 --gps serial --port COM3
    python main.py --source demo --no-gps
    python main.py --source video.mp4 --model best.onnx
"""

import argparse
import os
import signal
import sys
import time
from pathlib import Path

from .detector import RoadDamageDetector
from .gps_reader import GPSReader
from .temporal_filter import TemporalFilter
from .local_storage import LocalStorage
from .sync_client import SyncClient

try:
    import cv2
except ImportError:
    cv2 = None


def parse_args():
    parser = argparse.ArgumentParser(description="Dashcam Pothole Detector — Edge Module")
    parser.add_argument("--source", type=str, default="demo",
                        help="Video source: 0 (webcam), video.mp4, rtsp://..., demo")
    parser.add_argument("--model", type=str, default="best.onnx",
                        help="Path to ONNX model file")
    parser.add_argument("--conf", type=float, default=0.4,
                        help="Detection confidence threshold")
    parser.add_argument("--gps", type=str, default="demo",
                        choices=["demo", "serial", "gpsd", "none"],
                        help="GPS backend")
    parser.add_argument("--port", type=str, default="/dev/ttyUSB0",
                        help="GPS serial port")
    parser.add_argument("--no-gps", action="store_true",
                        help="Disable GPS")
    parser.add_argument("--api-url", type=str,
                        default=os.getenv("API_URL", "http://localhost:8000"))
    parser.add_argument("--api-key", type=str,
                        default=os.getenv("API_KEY", ""))
    parser.add_argument("--device-id", type=str,
                        default=os.getenv("DEVICE_ID", "dev-001"))
    parser.add_argument("--fps", type=int, default=5,
                        help="Processing FPS (skip frames to achieve)")
    parser.add_argument("--show", action="store_true",
                        help="Show video feed with detections overlay")
    parser.add_argument("--db", type=str, default="detections.db",
                        help="SQLite database path")
    parser.add_argument("--snapshots-dir", type=str, default="snapshots",
                        help="Directory to save detection snapshots")
    return parser.parse_args()


class EdgePipeline:
    """Main edge detection pipeline."""

    def __init__(self, args):
        self.args = args
        self.running = False

        # Components
        self.detector = RoadDamageDetector(
            model_path=args.model,
            conf_threshold=args.conf,
        )
        self.temporal_filter = TemporalFilter(min_hits=3, time_window=2.0)
        self.storage = LocalStorage(db_path=args.db)
        self.sync = SyncClient(
            storage=self.storage,
            api_url=args.api_url,
            api_key=args.api_key,
            device_id=args.device_id,
        )
        self.gps = None
        if not args.no_gps and args.gps != "none":
            self.gps = GPSReader(backend=args.gps, port=args.port)

        # Snapshots directory
        self.snapshots_dir = Path(args.snapshots_dir)
        self.snapshots_dir.mkdir(parents=True, exist_ok=True)

        # Stats
        self.frame_count = 0
        self.detection_count = 0
        self.start_time = 0

    def start(self):
        """Start all components and run the main loop."""
        self.running = True
        self.start_time = time.time()

        # Start GPS
        if self.gps:
            self.gps.start()

        # Start sync
        self.sync.start()

        print("\n" + "=" * 60)
        print("🚗 Dashcam Pothole Detector — Edge Module")
        print("=" * 60)
        print(f"   Source:    {self.args.source}")
        print(f"   Model:    {self.args.model}")
        print(f"   GPS:      {self.args.gps if not self.args.no_gps else 'disabled'}")
        print(f"   API:      {self.args.api_url}")
        print(f"   Device:   {self.args.device_id}")
        print(f"   Target FPS: {self.args.fps}")
        print("=" * 60 + "\n")

        # Signal handler for graceful shutdown
        signal.signal(signal.SIGINT, lambda s, f: self.stop())
        signal.signal(signal.SIGTERM, lambda s, f: self.stop())

        try:
            if self.args.source == "demo":
                self._run_demo_loop()
            else:
                self._run_video_loop()
        except KeyboardInterrupt:
            pass
        finally:
            self.stop()

    def stop(self):
        """Graceful shutdown."""
        if not self.running:
            return
        self.running = False

        print("\n🛑 Shutting down...")
        if self.gps:
            self.gps.stop()
        self.sync.stop()

        # Print final stats
        elapsed = time.time() - self.start_time
        stats = self.storage.get_stats()
        print(f"\n📊 Session stats:")
        print(f"   Duration:   {elapsed:.1f}s")
        print(f"   Frames:     {self.frame_count}")
        print(f"   Detections: {self.detection_count}")
        print(f"   Storage:    {stats}")

        self.storage.close()

    def _run_demo_loop(self):
        """Run detection loop with synthetic frames (no camera needed)."""
        import numpy as np

        print("🎬 Demo mode — generating synthetic frames\n")
        frame_interval = 1.0 / self.args.fps

        while self.running:
            t_start = time.time()

            # Create a dummy frame
            frame = np.random.randint(0, 255, (480, 640, 3), dtype=np.uint8)
            self._process_frame(frame)

            # Rate limiting
            elapsed = time.time() - t_start
            sleep_time = frame_interval - elapsed
            if sleep_time > 0:
                time.sleep(sleep_time)

    def _run_video_loop(self):
        """Run detection loop with real video source."""
        if cv2 is None:
            print("❌ OpenCV not installed. Install: pip install opencv-python")
            return

        source = self.args.source
        if source.isdigit():
            source = int(source)

        cap = cv2.VideoCapture(source)
        if not cap.isOpened():
            print(f"❌ Cannot open video source: {self.args.source}")
            return

        src_fps = cap.get(cv2.CAP_PROP_FPS) or 30
        frame_skip = max(1, int(src_fps / self.args.fps))
        frame_idx = 0

        print(f"🎬 Video source opened (src_fps={src_fps:.0f}, skip={frame_skip})")

        while self.running:
            ret, frame = cap.read()
            if not ret:
                if isinstance(source, str) and not source.startswith("rtsp"):
                    print("📹 End of video")
                    break
                time.sleep(0.1)
                continue

            frame_idx += 1
            if frame_idx % frame_skip != 0:
                continue

            self._process_frame(frame)

            # Display
            if self.args.show:
                cv2.imshow("Dashcam Pothole Detector", frame)
                if cv2.waitKey(1) & 0xFF == ord("q"):
                    break

        cap.release()
        if self.args.show:
            cv2.destroyAllWindows()

    def _process_frame(self, frame):
        """Process a single frame through the detection pipeline."""
        self.frame_count += 1

        # 1. Run detection
        raw_detections = self.detector.detect(frame)

        # 2. Temporal filtering
        confirmed = self.temporal_filter.update(raw_detections)

        # 3. Save confirmed detections
        for det in confirmed:
            self.detection_count += 1
            gps_data = self.gps.position.to_dict() if self.gps else {"lat": 0, "lon": 0}

            # Save snapshot
            snapshot_path = None
            if cv2 is not None:
                snap_name = f"{int(time.time())}_{det.class_name}_{self.detection_count}.jpg"
                snapshot_path = str(self.snapshots_dir / snap_name)
                try:
                    cv2.imwrite(snapshot_path, frame)
                except Exception:
                    snapshot_path = None

            row_id = self.storage.save_detection(
                detection=det.to_dict(),
                gps=gps_data,
                snapshot_path=snapshot_path,
            )

            print(
                f"  🔍 #{row_id} {det.class_name} "
                f"(conf={det.confidence:.2f}) "
                f"@ ({gps_data.get('lat', 0):.5f}, {gps_data.get('lon', 0):.5f})"
            )

        # Periodic status
        if self.frame_count % 100 == 0:
            stats = self.storage.get_stats()
            filter_stats = self.temporal_filter.stats
            pos = self.gps.position if self.gps else None
            print(
                f"  📊 frame={self.frame_count} "
                f"detections={self.detection_count} "
                f"pending_sync={stats['pending']} "
                f"tracks={filter_stats['active_tracks']}"
                + (f" gps=({pos.lat:.5f},{pos.lon:.5f})" if pos and pos.is_valid else "")
            )


def main():
    args = parse_args()
    pipeline = EdgePipeline(args)
    pipeline.start()


if __name__ == "__main__":
    main()
