# 🛣️ Dashcam Pothole Detector

Языки: [English](README.md) | [Русский](README.ru.md) | [中文](README.zh-CN.md)

Система автоматического мониторинга качества дорожного покрытия на основе видеопотока с автомобильного видеорегистратора.

## Архитектура

```text
┌─────────────────┐     ┌──────────────────┐     ┌─────────────────────┐
│  Бортовой модуль │────▶│  Серверный модуль │────▶│  Веб-панель / API   │
│  (Edge-device)   │     │  (Backend)        │     │  (Dashboard)        │
└─────────────────┘     └──────────────────┘     └─────────────────────┘
```

## Компоненты

| Модуль | Описание | Стек |
|--------|----------|------|
| `ml_pipeline/` | Обучение и экспорт ML-модели | PyTorch, Ultralytics YOLOv8 |
| `edge_module/` | Бортовой модуль детекции | Python, OpenCV, ONNX Runtime |
| `backend/` | REST API сервер | FastAPI, PostgreSQL + PostGIS |
| `frontend/` | Веб-панель мониторинга | React, TypeScript, Leaflet |

## Быстрый старт

### Docker Compose (рекомендуется)

```bash
cp .env.example .env
docker-compose up --build
```

- **Backend API:** http://localhost:8000/docs
- **Frontend:** http://localhost:3000
- **MinIO Console:** http://localhost:9001

### Локальная разработка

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

## Классы дефектов

| ID | Класс | Описание |
|----|-------|----------|
| 0 | pothole | Яма, выбоина |
| 1 | crack_longitudinal | Продольная трещина |
| 2 | crack_transverse | Поперечная трещина |
| 3 | crack_alligator | Сетка трещин |
| 4 | patch_deteriorated | Разрушенная заплатка |
| 5 | marking_faded | Стёртая разметка |

## Лицензия

MIT
