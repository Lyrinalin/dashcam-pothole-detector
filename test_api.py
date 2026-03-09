import json
import urllib.request
import urllib.parse

data = {
    "device_id": "edge-device-01",
    "detections": [{
        "timestamp": 1782345000,
        "class_id": 1,
        "class_name": "pothole",
        "confidence": 0.95,
        "bbox": [10.0, 10.0, 50.0, 50.0],
        "area_ratio": 0.05,
        "lat": 55.7558,
        "lon": 37.6173,
        "speed_kmh": 60.5,
        "heading": 90.0,
        "image_path": "/tmp/snapshots/123.jpg"
    }]
}

req = urllib.request.Request("http://localhost:8000/api/v1/detections/batch")
req.add_header("Content-Type", "application/json")
req.add_header("X-API-Key", "test-api-key-123")

try:
    response = urllib.request.urlopen(req, data=json.dumps(data).encode("utf-8"))
    print("SUCCESS:", response.read().decode("utf-8"))
except Exception as e:
    print("FAILED:", e)
    if hasattr(e, 'read'):
        print(e.read().decode("utf-8"))
