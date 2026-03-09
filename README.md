# 🛣️ Dashcam Pothole Detector

Languages: [English](README.md) | [Русский](README.ru.md) | [中文](README.zh-CN.md)

An automatic road surface quality monitoring system based on a car dashcam video stream.

## Architecture

```text
┌─────────────────┐     ┌──────────────────┐     ┌─────────────────────┐
│   Edge Module   │────▶│  Backend Server  │────▶│   Web Dashboard     │
│  (Edge-device)  │     │  (Backend)       │     │  (Dashboard / API)  │
└─────────────────┘     └──────────────────┘     └─────────────────────┘
```

## Components

| Module | Description | Stack |
|--------|-------------|-------|
| `ml_pipeline/` | ML model training and export | PyTorch, Ultralytics YOLOv8 |
| `edge_module/` | On-board detection module | Python, OpenCV, ONNX Runtime |
| `backend/` | REST API server | FastAPI, PostgreSQL + PostGIS |
| `frontend/` | Web monitoring dashboard | React, TypeScript, Leaflet |

## Quick Start

### Docker Compose (Recommended)

```bash
cp .env.example .env
docker-compose up --build
```

- **Backend API:** http://localhost:8000/docs
- **Frontend:** http://localhost:3000
- **MinIO Console:** http://localhost:9001

### Local Development

**Backend:**
```bash
cd backend
python -m venv venv && venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

**Frontend:**
```bash
cd frontend
npm install
npm run dev
```

**Edge Module:**
```bash
cd edge_module
pip install -r requirements.txt
python main.py --source demo --no-gps
```

## Defect Classes

| ID | Class | Description |
|----|-------|-------------|
| 0 | pothole | Pothole |
| 1 | crack_longitudinal | Longitudinal crack |
| 2 | crack_transverse | Transverse crack |
| 3 | crack_alligator | Alligator cracking |
| 4 | patch_deteriorated | Deteriorated patch |
| 5 | marking_faded | Faded road marking |

## License

MIT
