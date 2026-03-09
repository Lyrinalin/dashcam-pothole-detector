# 🛣️ Dashcam Pothole Detector

语言: [English](README.md) | [Русский](README.ru.md) | [中文](README.zh-CN.md)

基于汽车行车记录仪视频流的路面质量自动监控系统。

## 架构

```text
┌─────────────────┐     ┌──────────────────┐     ┌─────────────────────┐
│    边缘模块     │────▶│    后端服务器    │────▶│      Web 仪表板     │
│  (Edge-device)  │     │    (Backend)     │     │  (Dashboard / API)  │
└─────────────────┘     └──────────────────┘     └─────────────────────┘
```

## 组件

| 模块 | 描述 | 技术栈 |
|--------|-------------|-------|
| `ml_pipeline/` | 机器学习模型训练与导出 | PyTorch, Ultralytics YOLOv8 |
| `edge_module/` | 车载检测模块 | Python, OpenCV, ONNX Runtime |
| `backend/` | REST API 服务器 | FastAPI, PostgreSQL + PostGIS |
| `frontend/` | Web 监控仪表板 | React, TypeScript, Leaflet |

## 快速开始

### Docker Compose（推荐）

```bash
cp .env.example .env
docker-compose up --build
```

- **Backend API:** http://localhost:8000/docs
- **Frontend:** http://localhost:3000
- **MinIO Console:** http://localhost:9001

### 本地开发

**后端 (Backend):**
```bash
cd backend
python -m venv venv && venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

**前端 (Frontend):**
```bash
cd frontend
npm install
npm run dev
```

**边缘模块 (Edge Module):**
```bash
cd edge_module
pip install -r requirements.txt
python main.py --source demo --no-gps
```

## 缺陷类别

| ID | 类别 | 描述 |
|----|-------|-------------|
| 0 | pothole | 坑洼 |
| 1 | crack_longitudinal | 纵向裂缝 |
| 2 | crack_transverse | 横向裂缝 |
| 3 | crack_alligator | 龟裂 (网状裂缝) |
| 4 | patch_deteriorated | 破损修补 |
| 5 | marking_faded | 褪色的道路标线 |

## 许可证

MIT
