"""
Road Damage Detection — Training Script
Обучение YOLOv8m на датасете дорожных дефектов.

Usage:
    python train.py
    python train.py --model yolov8s.pt --epochs 100 --batch 32
    python train.py --resume runs/road_damage/yolov8m_v1/weights/last.pt
"""

import argparse
from pathlib import Path
from ultralytics import YOLO


def parse_args():
    parser = argparse.ArgumentParser(description="Train YOLOv8 for road damage detection")
    parser.add_argument("--model", type=str, default="yolov8m.pt",
                        help="Pretrained model (yolov8n/s/m/l/x.pt)")
    parser.add_argument("--data", type=str, default="data.yaml",
                        help="Path to data.yaml")
    parser.add_argument("--epochs", type=int, default=150,
                        help="Number of training epochs")
    parser.add_argument("--imgsz", type=int, default=640,
                        help="Input image size")
    parser.add_argument("--batch", type=int, default=16,
                        help="Batch size (adjust for your GPU)")
    parser.add_argument("--device", type=str, default="0",
                        help="Device: 0, 1, cpu")
    parser.add_argument("--name", type=str, default="yolov8m_v1",
                        help="Experiment name")
    parser.add_argument("--resume", type=str, default=None,
                        help="Resume training from checkpoint")
    parser.add_argument("--workers", type=int, default=0,
                        help="Number of dataloader workers (0 for Windows)")
    return parser.parse_args()


def train(args):
    # Load model
    if args.resume:
        print(f"Resuming training from {args.resume}")
        model = YOLO(args.resume)
    else:
        print(f"Loading pretrained model: {args.model}")
        model = YOLO(args.model)

    # Training with optimized hyperparameters for road damage
    results = model.train(
        data=args.data,
        epochs=args.epochs,
        imgsz=args.imgsz,
        batch=args.batch,
        device=args.device,

        # Early stopping
        patience=30,

        # Optimizer
        lr0=0.01,
        lrf=0.01,
        optimizer="AdamW",
        weight_decay=0.0005,
        warmup_epochs=5,
        cos_lr=True,

        # Augmentations (optimized for dashcam road footage)
        mosaic=1.0,
        mixup=0.1,
        hsv_h=0.015,
        hsv_s=0.3,
        hsv_v=0.3,
        degrees=5.0,
        translate=0.1,
        scale=0.5,
        fliplr=0.5,
        erasing=0.1,

        # Output
        project="runs/road_damage",
        name=args.name,
        exist_ok=True,
        save=True,
        save_period=10,
        plots=True,
        verbose=True,
        workers=args.workers,
    )

    print("\n✅ Training complete!")
    print(f"   Best model: runs/road_damage/{args.name}/weights/best.pt")
    print(f"   Results:    runs/road_damage/{args.name}/results.csv")

    return results


if __name__ == "__main__":
    args = parse_args()
    train(args)
