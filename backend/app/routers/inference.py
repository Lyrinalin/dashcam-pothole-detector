import io
import cv2
import numpy as np
from PIL import Image
from fastapi import APIRouter, UploadFile, File, HTTPException
from pydantic import BaseModel
from typing import List
from ultralytics import YOLO
import os

router = APIRouter(prefix="/inference", tags=["Inference"])

# Load model (lazy load or on startup)
# Assuming the file is executed from the backend directory, the ml_pipeline is at ../ml_pipeline
MODEL_PATH = os.path.join(os.path.dirname(__file__), "../../../ml_pipeline/runs/detect/runs/road_damage/yolov8m_v1/weights/best.pt")

model = None

def get_model():
    global model
    if model is None:
        try:
            model = YOLO(MODEL_PATH)
        except Exception as e:
            print(f"Model load error: {e}")
            raise HTTPException(status_code=500, detail="Could not load model. Ensure it has been trained.")
    return model

class DetectionBox(BaseModel):
    class_id: int
    class_name: str
    confidence: float
    bbox: List[float]  # [x1, y1, x2, y2]

class InferenceResponse(BaseModel):
    status: str
    detections: List[DetectionBox]

@router.post("/", response_model=InferenceResponse)
async def run_inference(file: UploadFile = File(...)):
    """Run YOLOv8 inference on an uploaded image."""
    if not file.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="File must be an image.")

    try:
        contents = await file.read()
        nparr = np.frombuffer(contents, np.uint8)
        img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        
        # Load model
        m = get_model()
        
        # Run inference
        results = m.predict(img, conf=0.25)
        
        detections = []
        for r in results:
            boxes = r.boxes
            for box in boxes:
                cls_id = int(box.cls[0].item())
                conf = float(box.conf[0].item())
                xyxy = box.xyxy[0].tolist()
                name = m.names[cls_id]
                
                detections.append(DetectionBox(
                    class_id=cls_id,
                    class_name=name,
                    confidence=conf,
                    bbox=xyxy
                ))

        return InferenceResponse(status="success", detections=detections)

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
