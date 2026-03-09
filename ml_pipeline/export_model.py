"""
Road Damage Detection — Model Export Script
Экспорт обученной модели в различные форматы для деплоя.

Usage:
    python export_model.py --model runs/road_damage/yolov8m_v1/weights/best.pt
    python export_model.py --model best.pt --format onnx
    python export_model.py --model best.pt --format all
"""

import argparse
from pathlib import Path
from ultralytics import YOLO


EXPORT_FORMATS = {
    "onnx": {"format": "onnx", "opset": 17, "simplify": True},
    "tensorrt": {"format": "engine", "half": True},
    "openvino": {"format": "openvino", "half": True},
    "tflite": {"format": "tflite"},
    "coreml": {"format": "coreml"},
}


def parse_args():
    parser = argparse.ArgumentParser(description="Export YOLO model")
    parser.add_argument("--model", type=str, required=True,
                        help="Path to trained .pt model")
    parser.add_argument("--format", type=str, default="onnx",
                        choices=list(EXPORT_FORMATS.keys()) + ["all"],
                        help="Export format")
    parser.add_argument("--imgsz", type=int, default=640,
                        help="Input image size")
    parser.add_argument("--device", type=str, default="0",
                        help="Device for TensorRT export")
    return parser.parse_args()


def export_model(args):
    model = YOLO(args.model)
    formats = list(EXPORT_FORMATS.keys()) if args.format == "all" else [args.format]

    for fmt in formats:
        print(f"\n{'='*50}")
        print(f"Exporting to {fmt.upper()}...")
        print(f"{'='*50}")

        try:
            kwargs = EXPORT_FORMATS[fmt].copy()
            kwargs["imgsz"] = args.imgsz

            if fmt == "tensorrt":
                kwargs["device"] = args.device

            path = model.export(**kwargs)
            print(f"✅ Exported: {path}")

        except Exception as e:
            print(f"❌ Failed to export {fmt}: {e}")
            if fmt == "tensorrt":
                print("   TensorRT requires NVIDIA GPU and TensorRT installed")
            elif fmt == "coreml":
                print("   CoreML export requires macOS")


if __name__ == "__main__":
    args = parse_args()
    export_model(args)
