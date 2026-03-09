"""
Road Damage Detection — Evaluation Script
Оценка качества модели на тестовом наборе данных.

Usage:
    python evaluate.py --model runs/road_damage/yolov8m_v1/weights/best.pt
"""

import argparse
import json
from pathlib import Path
from ultralytics import YOLO


def parse_args():
    parser = argparse.ArgumentParser(description="Evaluate YOLO model")
    parser.add_argument("--model", type=str, required=True,
                        help="Path to trained .pt model")
    parser.add_argument("--data", type=str, default="data.yaml",
                        help="Path to data.yaml")
    parser.add_argument("--split", type=str, default="test",
                        choices=["val", "test"],
                        help="Dataset split to evaluate on")
    parser.add_argument("--imgsz", type=int, default=640)
    parser.add_argument("--save-json", type=str, default=None,
                        help="Save metrics to JSON file")
    return parser.parse_args()


# Target metrics from TZ
TARGETS = {
    "mAP50": 0.70,
    "mAP50-95": 0.45,
    "precision": 0.75,
    "recall": 0.70,
}


def evaluate(args):
    model = YOLO(args.model)

    print(f"Evaluating on '{args.split}' split...")
    metrics = model.val(data=args.data, split=args.split, imgsz=args.imgsz)

    # Overall metrics
    results = {
        "mAP50": float(metrics.box.map50),
        "mAP50-95": float(metrics.box.map),
    }

    print("\n" + "=" * 60)
    print("OVERALL METRICS")
    print("=" * 60)
    print(f"{'Metric':<15} {'Value':>8} {'Target':>8} {'Status':>8}")
    print("-" * 45)

    for metric, value in results.items():
        target = TARGETS.get(metric, None)
        status = "✅" if target and value >= target else "❌"
        target_str = f"{target:.2f}" if target else "—"
        print(f"{metric:<15} {value:>8.4f} {target_str:>8} {status:>8}")

    # Per-class metrics
    print("\n" + "=" * 60)
    print("PER-CLASS METRICS")
    print("=" * 60)
    print(f"{'Class':<25} {'Precision':>10} {'Recall':>10} {'mAP50':>10}")
    print("-" * 55)

    per_class = {}
    for i, name in enumerate(metrics.names.values()):
        p = float(metrics.box.p[i]) if i < len(metrics.box.p) else 0
        r = float(metrics.box.r[i]) if i < len(metrics.box.r) else 0
        ap = float(metrics.box.ap50[i]) if i < len(metrics.box.ap50) else 0
        per_class[name] = {"precision": p, "recall": r, "mAP50": ap}
        print(f"{name:<25} {p:>10.4f} {r:>10.4f} {ap:>10.4f}")

    results["per_class"] = per_class

    # Save to JSON
    if args.save_json:
        output_path = Path(args.save_json)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        with open(output_path, "w") as f:
            json.dump(results, f, indent=2)
        print(f"\n📄 Metrics saved to {output_path}")

    return results


if __name__ == "__main__":
    args = parse_args()
    evaluate(args)
