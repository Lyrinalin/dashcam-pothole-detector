"""
Road Damage Detector — ONNX Runtime Inference
Инференс модели YOLO через ONNX Runtime для edge-устройств.
"""

import time
import numpy as np

try:
    import onnxruntime as ort
except ImportError:
    ort = None

try:
    import cv2
except ImportError:
    cv2 = None


CLASS_NAMES = [
    "pothole",
    "crack_longitudinal",
    "crack_transverse",
    "crack_alligator",
    "patch_deteriorated",
    "marking_faded",
]


class Detection:
    """Single detection result."""

    __slots__ = ("class_id", "class_name", "confidence", "bbox", "area_ratio")

    def __init__(self, class_id: int, confidence: float, bbox: tuple, img_area: float):
        self.class_id = class_id
        self.class_name = CLASS_NAMES[class_id] if class_id < len(CLASS_NAMES) else "unknown"
        self.confidence = round(confidence, 4)
        self.bbox = bbox  # (x1, y1, x2, y2)
        w = bbox[2] - bbox[0]
        h = bbox[3] - bbox[1]
        self.area_ratio = round((w * h) / img_area, 6) if img_area > 0 else 0

    def to_dict(self) -> dict:
        return {
            "class_id": self.class_id,
            "class_name": self.class_name,
            "confidence": self.confidence,
            "bbox": list(self.bbox),
            "area_ratio": self.area_ratio,
        }

    def __repr__(self):
        return f"<Detection {self.class_name} conf={self.confidence:.2f}>"


class RoadDamageDetector:
    """YOLO model inference via ONNX Runtime."""

    def __init__(
        self,
        model_path: str = "best.onnx",
        conf_threshold: float = 0.4,
        iou_threshold: float = 0.5,
        input_size: int = 640,
    ):
        self.conf_threshold = conf_threshold
        self.iou_threshold = iou_threshold
        self.input_size = input_size
        self.model_path = model_path
        self.session = None

        if ort is None:
            print("⚠️  onnxruntime not installed — running in DEMO mode")
            return

        try:
            providers = ["CUDAExecutionProvider", "CPUExecutionProvider"]
            self.session = ort.InferenceSession(model_path, providers=providers)
            self.input_name = self.session.get_inputs()[0].name
            print(f"✅ Model loaded: {model_path}")
            print(f"   Providers: {self.session.get_providers()}")
        except Exception as e:
            print(f"⚠️  Failed to load model: {e} — running in DEMO mode")
            self.session = None

    def preprocess(self, frame: np.ndarray) -> np.ndarray:
        """Preprocess frame for YOLO inference."""
        if cv2 is None:
            return np.zeros((1, 3, self.input_size, self.input_size), dtype=np.float32)

        img = cv2.resize(frame, (self.input_size, self.input_size))
        img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        img = img.astype(np.float32) / 255.0
        img = np.transpose(img, (2, 0, 1))
        img = np.expand_dims(img, axis=0)
        return img

    def postprocess(
        self, outputs: np.ndarray, orig_w: int, orig_h: int
    ) -> list:
        """Parse YOLO output to Detection objects."""
        detections = []
        if outputs is None or len(outputs) == 0:
            return detections

        # YOLO output shape: (1, num_classes+4, num_boxes)
        preds = outputs[0]
        if preds.ndim == 3:
            preds = preds[0]  # Remove batch dim

        # Transpose if needed: (num_classes+4, N) -> (N, num_classes+4)
        if preds.shape[0] < preds.shape[1]:
            preds = preds.T

        img_area = orig_w * orig_h
        scale_x = orig_w / self.input_size
        scale_y = orig_h / self.input_size

        for det in preds:
            cx, cy, w, h = det[:4]
            class_scores = det[4:]
            class_id = int(np.argmax(class_scores))
            confidence = float(class_scores[class_id])

            if confidence < self.conf_threshold:
                continue

            # Convert center to corner format and scale
            x1 = (cx - w / 2) * scale_x
            y1 = (cy - h / 2) * scale_y
            x2 = (cx + w / 2) * scale_x
            y2 = (cy + h / 2) * scale_y

            # Clip to image bounds
            x1 = max(0, min(x1, orig_w))
            y1 = max(0, min(y1, orig_h))
            x2 = max(0, min(x2, orig_w))
            y2 = max(0, min(y2, orig_h))

            detections.append(Detection(class_id, confidence, (x1, y1, x2, y2), img_area))

        # NMS
        if len(detections) > 1:
            detections = self._nms(detections)

        return detections

    def _nms(self, detections: list) -> list:
        """Non-Maximum Suppression."""
        detections.sort(key=lambda d: d.confidence, reverse=True)
        keep = []

        while detections:
            best = detections.pop(0)
            keep.append(best)
            detections = [
                d for d in detections
                if self._iou(best.bbox, d.bbox) < self.iou_threshold
                or d.class_id != best.class_id
            ]

        return keep

    @staticmethod
    def _iou(box1, box2) -> float:
        x1 = max(box1[0], box2[0])
        y1 = max(box1[1], box2[1])
        x2 = min(box1[2], box2[2])
        y2 = min(box1[3], box2[3])
        inter = max(0, x2 - x1) * max(0, y2 - y1)
        area1 = (box1[2] - box1[0]) * (box1[3] - box1[1])
        area2 = (box2[2] - box2[0]) * (box2[3] - box2[1])
        union = area1 + area2 - inter
        return inter / union if union > 0 else 0

    def detect(self, frame: np.ndarray) -> list:
        """Run detection on a single frame. Returns list of Detection objects."""
        if frame is None:
            return []

        orig_h, orig_w = frame.shape[:2]

        # Demo mode — return synthetic detections
        if self.session is None:
            return self._demo_detect(orig_w, orig_h)

        blob = self.preprocess(frame)
        outputs = self.session.run(None, {self.input_name: blob})
        return self.postprocess(outputs, orig_w, orig_h)

    def _demo_detect(self, w: int, h: int) -> list:
        """Generate random demo detections for testing without model."""
        import random
        if random.random() > 0.3:
            return []
        class_id = random.randint(0, len(CLASS_NAMES) - 1)
        cx, cy = random.randint(100, w - 100), random.randint(200, h - 100)
        bw, bh = random.randint(40, 150), random.randint(30, 120)
        return [
            Detection(
                class_id,
                round(random.uniform(0.5, 0.95), 4),
                (cx - bw // 2, cy - bh // 2, cx + bw // 2, cy + bh // 2),
                w * h,
            )
        ]
