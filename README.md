# SafeGuard AI — Integrated Industrial HSE Monitor

SafeGuard AI is a real-time, computer vision-based industrial Health, Safety & Environment (HSE) monitoring system. It leverages YOLOv8 and ByteTrack to ensure workplace safety by detecting PPE compliance and falls, while maintaining worker privacy through real-time GDPR-compliant face blurring.

## Features
- **PPE Compliance Detection** — Hardhat, Safety Vest detection via YOLOv8 + ByteTrack
- **Fall Detection** — Bounding box aspect ratio heuristic with temporal persistence
- **Privacy Mode** — Real-time Gaussian face blurring (GDPR compliant)
- **Shift Compliance Score** — Zone-based safety percentage metric
- **Evidence Locker** — Auto-captured violation snapshots with annotations
- **Smart Glitch Filtering** — Temporal persistence to eliminate false alarms

## Tech Stack
- **Frontend:** React 18 + Vite + Recharts + Lucide Icons
- **Backend:** Python FastAPI + SQLAlchemy + SQLite
- **AI Engine:** YOLOv8 Nano + ByteTrack (Ultralytics)
- **Computer Vision:** OpenCV

## Quick Start

### 1. Backend
```bash
cd backend
pip install -r requirements.txt
# Place your trained model at: backend/models/best.pt
uvicorn main:app --reload --port 8000```

### 2. Frontend
```bash
cd frontend
npm install
cd frontend
npm run dev

### 3. Open Dashboard
Visit **http://localhost:5173** in your browser.

## Project Structure
```
SafeGaurd AI/
├── backend/
│   ├── main.py              # FastAPI entry point
│   ├── config.py             # All configuration constants
│   ├── database.py           # SQLite connection
│   ├── models.py             # ORM models
│   ├── schemas.py            # Pydantic schemas
│   ├── services/             # AI engine modules
│   │   ├── detector.py       # YOLOv8 + ByteTrack
│   │   ├── ppe_logic.py      # PPE compliance rules
│   │   ├── fall_detector.py  # Fall detection heuristic
│   │   ├── privacy.py        # Face blurring
│   │   ├── compliance_score.py
│   │   ├── glitch_filter.py  # Temporal persistence
│   │   └── evidence_locker.py
│   ├── pipeline/             # Video streaming pipeline
│   │   ├── producer.py       # Frame capture thread
│   │   ├── consumer.py       # AI inference thread
│   │   └── stream_manager.py # Pipeline orchestrator
│   ├── routers/              # REST API endpoints
│   ├── models/               # YOLOv8 weights (best.pt)
│   └── snapshots/            # Auto-captured evidence
└── frontend/
    └── src/
        ├── components/       # Layout shell
        ├── pages/            # Dashboard, Violations, Analytics, Evidence, Settings
        └── services/         # API client
```

## Model Setup
Place your trained YOLOv8 model file at:
```
backend/models/best.pt
```
The model should be trained on the SH17 PPE detection dataset.
