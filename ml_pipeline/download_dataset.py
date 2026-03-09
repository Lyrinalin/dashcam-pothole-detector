from roboflow import Roboflow
import os
import argparse
import yaml

def main():
    parser = argparse.ArgumentParser(description='Download Roboflow Dataset')
    parser.add_argument('--api-key', type=str, required=True, help='Roboflow API Key')
    args = parser.parse_args()

    rf = Roboflow(api_key=args.api_key)
    project = rf.workspace("yeeun-kim-fyvoj").project("pothole-vhmow")
    
    # Downloading dataset version 18 in YOLOv8 format
    print("Downloading dataset...")
    dataset = project.version(18).download("yolov8")
    
    print(f"Dataset downloaded to: {dataset.location}")
    print("\nNext steps:")
    print(f"1. You do not need to update data.yaml manually. Run the training command:")
    print(f"python train.py --data {dataset.location}/data.yaml --epochs 50 --batch 16")

if __name__ == "__main__":
    main()
