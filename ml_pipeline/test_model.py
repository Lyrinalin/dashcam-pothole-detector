"""
Road Damage Detection — Test Script
Скрипт для тестирования обученной модели YOLOv8 на картинках или видео.

Usage:
    python test_model.py --source pothole-18/test/images/some_image.jpg
    python test_model.py --source path/to/video.mp4
"""

import argparse
from pathlib import Path
from ultralytics import YOLO


def parse_args():
    parser = argparse.ArgumentParser(description="Test trained YOLOv8 model")
    parser.add_argument("--model", type=str, default="runs/detect/runs/road_damage/yolov8m_v1/weights/best.pt",
                        help="Path to the trained model weights (default: best.pt from yolov8m_v1)")
    parser.add_argument("--source", type=str, required=True,
                        help="Path to image, video, or directory to text")
    parser.add_argument("--conf", type=float, default=0.25,
                        help="Confidence threshold for predictions")
    parser.add_argument("--save", action="store_true", default=True,
                        help="Save results to runs/detect/predict")
    parser.add_argument("--show", action="store_true",
                        help="Show results in a window (requires GUI)")
    return parser.parse_args()


def test(args):
    # Load the trained model
    print(f"Loading trained model from {args.model}...")
    try:
        model = YOLO(args.model)
    except Exception as e:
        print(f"❌ Error loading model: {e}")
        print("Please check if the file path is correct. Did the training complete successfully?")
        return

    # Run batched inference on a list of images
    print(f"Running inference on {args.source}...")
    results = model(
        source=args.source,
        conf=args.conf,
        save=args.save,
        show=args.show
    )  # return a list of Results objects

    if args.save:
        save_dir = results[0].save_dir if len(results) > 0 else "Unknown"
        print(f"\n✅ Testing complete! Results saved to directory:")
        print(f"   {save_dir}")

if __name__ == "__main__":
    args = parse_args()
    test(args)
