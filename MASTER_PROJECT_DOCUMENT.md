# MASTER PROJECT DOCUMENT — SafeGuard AI

## Integrated Industrial Health, Safety & Environment (HSE) Monitor

---

> **Document Version:** 1.0  
> **Generated:** April 5, 2026  
> **Classification:** Comprehensive Technical Reference  
> **Purpose:** Foundational context for developer onboarding, AI comprehension, slide deck preparation, 60-page project report expansion, and academic research paper authoring.

---

# TABLE OF CONTENTS

1. [Executive Meta-Summary](#1-executive-meta-summary)
2. [System Architecture & Design](#2-system-architecture--design)
3. [Module-Level Deep Dive](#3-module-level-deep-dive)
   - 3.1 [Backend Core Infrastructure](#31-backend-core-infrastructure)
   - 3.2 [AI Services Layer](#32-ai-services-layer)
   - 3.3 [Video Processing Pipeline](#33-video-processing-pipeline)
   - 3.4 [REST API Routers](#34-rest-api-routers)
   - 3.5 [Frontend Application](#35-frontend-application)
4. [Data Flow & State Management](#4-data-flow--state-management)
5. [Algorithmic Innovations & Methodology](#5-algorithmic-innovations--methodology)
6. [Security, Limitations & Future Scope](#6-security-limitations--future-scope)
7. [Appendices](#7-appendices)

---

# 1. EXECUTIVE META-SUMMARY

## 1.1 Project Name & Core Purpose

**SafeGuard AI** is a real-time, computer vision-based industrial Health, Safety & Environment (HSE) monitoring system designed to autonomously detect and report safety violations on industrial work sites. The system uses a custom-trained YOLOv8 Nano deep learning model combined with ByteTrack multi-object tracking to continuously analyze live video feeds—from webcams or RTSP-connected IP cameras—identifying workers and determining whether they are wearing the required Personal Protective Equipment (PPE), specifically hard hats, safety vests, gloves, and safety shoes. Beyond PPE compliance, the system incorporates a fall detection heuristic based on bounding box aspect ratio analysis, a GDPR-compliant privacy mode that applies real-time Gaussian face blurring, an automated evidence locker that captures annotated violation snapshots, and a zone-based shift compliance scoring engine.

SafeGuard AI exists to address a critical gap in industrial workplace safety: the reliance on manual safety officers to visually inspect large work zones for PPE compliance, a process that is inherently limited by human attention spans, shift rotations, and the impossibility of monitoring every worker simultaneously. By automating this surveillance with AI, the system provides 24/7 continuous monitoring, instant violation alerts via Twilio WhatsApp/SMS integration, a tamper-resistant photographic evidence trail, and quantitative safety analytics—all while respecting worker privacy through configurable face anonymization. The system is designed to be deployable on standard hardware with a single webcam, making it accessible to small and medium industrial operations without requiring expensive enterprise safety infrastructure.

## 1.2 Primary Target Audience / Use Case

| Audience | Use Case |
|---|---|
| **Industrial Safety Officers** | Real-time dashboard monitoring of PPE compliance across work zones |
| **Factory/Site Managers** | Shift-level safety compliance scoring and trend analytics |
| **HSE Compliance Departments** | Automated evidence capture for regulatory audits and incident documentation |
| **Construction Site Supervisors** | Fall detection and immediate "man down" alerting |
| **Occupational Health Researchers** | Quantitative safety behavior data collection and analysis |
| **AI/CV Academic Researchers** | Reference implementation of real-time multi-class PPE detection with temporal filtering |
| **Privacy-Conscious Organizations** | GDPR-compliant safety monitoring without facial identification |

**Primary Deployment Scenarios:**
- Construction sites requiring hard hat and safety vest enforcement
- Manufacturing plants with PPE compliance mandates
- Warehouses and logistics centers with forklift/fall hazard zones
- Oil & gas, chemical, and mining operations with strict HSE regulations

## 1.3 Tech Stack Snapshot

### Backend
- **Language:** Python 3.10+
- **Web Framework:** FastAPI 0.104.1 (async, OpenAPI auto-docs)
- **ASGI Server:** Uvicorn 0.24.0 (with standard extras for WebSocket support)
- **ORM:** SQLAlchemy 2.0.23
- **Database:** SQLite (file-based, zero-configuration)
- **Data Validation:** Pydantic 2.5.2
- **Computer Vision:** OpenCV (opencv-python-headless 4.8.1.78)
- **AI/ML Framework:** Ultralytics YOLOv8 (ultralytics 8.0.235)
- **Object Tracking:** ByteTrack (built into Ultralytics)
- **Image Processing:** Pillow 10.1.0, NumPy 1.26.2
- **Alert System:** Twilio SDK ≥8.0.0 (WhatsApp/SMS)
- **Environment Management:** python-dotenv ≥1.0.0
- **Async File Serving:** aiofiles 23.2.1
- **Form Parsing:** python-multipart 0.0.6

### Frontend
- **Language:** JavaScript (ES Modules)
- **UI Framework:** React 18.2.0
- **Build Tool:** Vite 5.0.8 (with @vitejs/plugin-react 4.2.1)
- **Routing:** React Router DOM 6.21.0
- **HTTP Client:** Axios 1.6.2
- **Charting:** Recharts 2.10.3 (LineChart, AreaChart, PieChart)
- **Icons:** Lucide React 0.294.0
- **Typography:** Inter (Google Fonts, weights 300–800)
- **CSS Architecture:** Vanilla CSS with CSS Custom Properties (design tokens)
- **Design System:** Custom dark-themed glassmorphism industrial UI

### AI Model
- **Architecture:** YOLOv8 Nano (YOLOv8n)
- **Training Dataset:** SH17 PPE Detection Dataset (17 classes)
- **Classes Detected:** Person, Head, Face, Glasses, Face-mask-medical, Face-guard, Ear, Earmuffs, Hands, Gloves, Foot, Shoes, Safety-vest, Tools, Helmet, Medical-suit, Safety-suit
- **Inference Input:** 640×640 pixel frames
- **Tracking Algorithm:** ByteTrack (persistent multi-object tracking)

### Infrastructure
- **Deployment:** Single-machine monolith (backend + frontend dev server)
- **API Proxy:** Vite dev server proxies `/api` to FastAPI on port 8000
- **Video Streaming:** MJPEG over HTTP (multipart/x-mixed-replace)
- **Real-time Metrics:** Server-Sent Events (SSE)
- **External Integrations:** Twilio (WhatsApp Sandbox / SMS / MMS)

---

# 2. SYSTEM ARCHITECTURE & DESIGN

## 2.1 High-Level Architecture

SafeGuard AI follows a **modular monolithic architecture** with a clear client-server separation. The system is composed of two primary deployment units:

1. **Backend (Python FastAPI):** Hosts the AI inference engine, video processing pipeline, REST API, SSE streaming, and database operations.
2. **Frontend (React SPA):** A single-page application that consumes the backend API to render a real-time monitoring dashboard with analytics and configuration interfaces.

The architecture can be characterized as a **Producer-Consumer Pipeline Pattern** at its core, wrapped in a **Service-Oriented Monolith**:

```
┌─────────────────────────────────────────────────────────────────────────┐
│                          FRONTEND (React SPA)                          │
│  ┌──────────┐ ┌───────────┐ ┌──────────┐ ┌──────────┐ ┌────────────┐  │
│  │Dashboard │ │Violations │ │Analytics │ │Evidence  │ │  Settings  │  │
│  │  (Live   │ │  (CRUD    │ │ (Charts  │ │ (Locker  │ │  (Config   │  │
│  │  Video + │ │  Table +  │ │ + Trends │ │  Gallery │ │  Sliders + │  │
│  │  Metrics)│ │  Filters) │ │ + Pie)   │ │  + Modal)│ │  Toggles)  │  │
│  └────┬─────┘ └─────┬─────┘ └────┬─────┘ └────┬─────┘ └─────┬──────┘  │
│       │             │            │             │             │         │
│       └─────────────┴────────────┴─────────────┴─────────────┘         │
│                              │ Axios / SSE / MJPEG                     │
│                              │ (Vite proxy → :8000)                    │
└──────────────────────────────┼─────────────────────────────────────────┘
                               │
        ═══════════════════════╪═══════════════════════════════
                               │
┌──────────────────────────────┼─────────────────────────────────────────┐
│                     BACKEND (FastAPI on Uvicorn)                       │
│                              │                                         │
│  ┌───────────────────────────┴──────────────────────────────────────┐  │
│  │                     REST API ROUTERS                             │  │
│  │  /api/stream  /api/violations  /api/compliance  /api/snapshots   │  │
│  │  /api/settings  /api/health                                      │  │
│  └──────────────────────┬──────────────────────────────────────────┘   │
│                         │                                              │
│  ┌──────────────────────┴──────────────────────────────────────┐      │
│  │               PIPELINE (Producer-Consumer)                  │      │
│  │  ┌──────────┐   Queue   ┌──────────┐   Queue   ┌────────┐  │      │
│  │  │ Producer │──────────▶│ Consumer │──────────▶│ Output │  │      │
│  │  │ (Camera  │  (raw     │ (AI      │ (annotated│ (MJPEG │  │      │
│  │  │  Capture)│  frames)  │ Inference│  frames)  │ Stream)│  │      │
│  │  └──────────┘           │ Pipeline)│           └────────┘  │      │
│  │                         └────┬─────┘                        │      │
│  └──────────────────────────────┼──────────────────────────────┘      │
│                                 │                                      │
│  ┌──────────────────────────────┼──────────────────────────────────┐  │
│  │                    AI SERVICES LAYER                             │  │
│  │  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────────────┐   │  │
│  │  │ Detector │ │PPE Logic │ │  Fall    │ │   Privacy        │   │  │
│  │  │ (YOLOv8 +│ │(Absence- │ │ Detector │ │   (Face Blur)    │   │  │
│  │  │ ByteTrack│ │ based)   │ │(Aspect   │ │   [3-Tier]       │   │  │
│  │  │         )│ │          │ │ Ratio)   │ │                  │   │  │
│  │  └──────────┘ └──────────┘ └──────────┘ └──────────────────┘   │  │
│  │  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────────────┐   │  │
│  │  │ Glitch   │ │Compliance│ │ Evidence │ │  Twilio Alerts   │   │  │
│  │  │ Filter   │ │ Score    │ │ Locker   │ │  (WhatsApp/SMS)  │   │  │
│  │  │(Temporal)│ │Calculator│ │(Snapshot)│ │                  │   │  │
│  │  └──────────┘ └──────────┘ └──────────┘ └──────────────────┘   │  │
│  └────────────────────────────────────────────────────────────────┘   │
│                                                                        │
│  ┌────────────────────────────────────────────────────────────────┐   │
│  │                    DATA LAYER                                   │   │
│  │  SQLAlchemy ORM ──▶ SQLite (safeguard.db)                      │   │
│  │  Tables: violations, compliance_logs, system_settings           │   │
│  └────────────────────────────────────────────────────────────────┘   │
└────────────────────────────────────────────────────────────────────────┘
```

**Key Architectural Decisions:**

1. **Producer-Consumer Threading Model:** Video capture (I/O-bound) and AI inference (CPU/GPU-bound) run on separate daemon threads, communicating via bounded `queue.Queue` instances. This decouples frame acquisition latency from inference latency.

2. **Singleton StreamManager:** The entire pipeline lifecycle is managed by a thread-safe singleton (`StreamManager`) using the `__new__` pattern with a threading lock, ensuring only one pipeline instance exists regardless of how many API endpoints reference it.

3. **Async MJPEG Streaming:** The video stream uses `generate_frames_async()` with `asyncio.sleep()` instead of blocking `time.sleep()`, preventing the FastAPI event loop from being blocked. This allows SSE metrics, REST endpoints, and the video stream to coexist on the same server without degradation.

4. **Asynchronous Database Writes:** Violation records are pushed to an in-memory queue (`db_violation_queue`) and written to SQLite by a dedicated background thread (`_db_writer_loop`), preventing disk I/O from blocking the video inference pipeline.

5. **Evidence Capture on Separate Threads:** Each evidence snapshot capture (disk I/O + JPEG encoding) is offloaded to a short-lived daemon thread to prevent frame processing stalls.

## 2.2 Component Interaction

### Communication Protocols

| Source | Destination | Protocol | Purpose |
|---|---|---|---|
| Frontend Dashboard | Backend `/api/stream/video` | HTTP GET (MJPEG) | Live annotated video feed |
| Frontend Dashboard | Backend `/api/stream/metrics` | SSE (Server-Sent Events) | Real-time metrics (500ms interval) |
| Frontend Pages | Backend `/api/*` | REST (Axios, JSON) | CRUD operations, settings, compliance |
| Backend Consumer | Twilio API | HTTPS (Twilio SDK) | WhatsApp/SMS violation alerts |
| Backend Consumer | Local Filesystem | Direct I/O | Evidence snapshot JPEG writes |
| Backend DB Writer | SQLite Database | SQLAlchemy ORM | Violation and compliance log persistence |
| Vite Dev Server | FastAPI | HTTP Reverse Proxy | `/api` path prefix proxied to `localhost:8000` |

### Request Flow (Typical Dashboard Load)

1. Browser loads React SPA from Vite dev server (port 5173)
2. `Dashboard.jsx` mounts → opens SSE connection to `/api/stream/metrics`
3. User clicks "Start Stream" → POST `/api/stream/start` → `StreamManager.start()`
4. Producer thread captures webcam frames → raw queue
5. Consumer thread dequeues → YOLO inference → PPE check → fall check → glitch filter → evidence capture → annotate frame → output queue
6. Dashboard renders `<img src="/api/stream/video">` → MJPEG stream from output queue
7. SSE pushes metrics JSON every 500ms → Dashboard updates metric cards in real-time

## 2.3 File Structure Overview

```
SafeGuard_AI/
├── README.md                          # Project documentation and quick start guide
│
├── backend/                           # Python FastAPI backend (AI + API + DB)
│   ├── main.py                        # FastAPI application entry point with lifespan management
│   ├── config.py                      # Centralized configuration constants and environment loading
│   ├── database.py                    # SQLAlchemy engine, session factory, and table creation
│   ├── models.py                      # ORM model definitions (Violation, ComplianceLog, SystemSettings)
│   ├── schemas.py                     # Pydantic request/response schemas for API serialization
│   ├── requirements.txt               # Python dependency manifest
│   ├── .env.example                   # Environment variable template (Twilio credentials)
│   ├── .env                           # Actual environment credentials (git-ignored)
│   ├── .gitignore                     # Git exclusion rules
│   ├── safeguard.db                   # SQLite database file (auto-created)
│   ├── alerts.log                     # Twilio alert dispatch log
│   │
│   ├── services/                      # AI engine and business logic modules
│   │   ├── __init__.py
│   │   ├── detector.py                # YOLOv8 model wrapper with ByteTrack tracking
│   │   ├── ppe_logic.py               # PPE compliance analysis (absence-based detection)
│   │   ├── fall_detector.py           # Fall detection via bounding box aspect ratio heuristic
│   │   ├── privacy.py                 # GDPR-compliant face blurring (3-tier strategy)
│   │   ├── compliance_score.py        # Zone-based shift compliance score calculator
│   │   ├── glitch_filter.py           # Temporal persistence filter for false alarm elimination
│   │   ├── evidence_locker.py         # Automated annotated snapshot capture and storage
│   │   └── twilio_alerts.py           # WhatsApp/SMS alert dispatcher with delivery verification
│   │
│   ├── pipeline/                      # Video streaming pipeline (Producer-Consumer pattern)
│   │   ├── __init__.py
│   │   ├── producer.py                # Dedicated camera frame capture thread
│   │   ├── consumer.py                # AI inference orchestrator thread (304 lines, core pipeline)
│   │   └── stream_manager.py          # Singleton pipeline lifecycle manager
│   │
│   ├── routers/                       # FastAPI REST API endpoint definitions
│   │   ├── __init__.py
│   │   ├── stream.py                  # Video feed (MJPEG), SSE metrics, start/stop control
│   │   ├── violations.py              # Violation CRUD (list, filter, get, delete)
│   │   ├── compliance.py              # Live compliance score, history, snapshot, reset
│   │   ├── snapshots.py               # Evidence image listing, serving, counting, deletion
│   │   └── settings.py                # System settings get/update with live pipeline propagation
│   │
│   ├── models/                        # Directory for YOLOv8 model weights
│   │   └── best.pt                    # Trained YOLOv8n weights (user-provided, SH17 dataset)
│   │
│   └── snapshots/                     # Auto-generated evidence snapshot images
│       └── *.jpg                      # Annotated violation captures
│
└── frontend/                          # React SPA dashboard
    ├── index.html                     # HTML shell with SEO meta tags and Google Fonts
    ├── package.json                   # Node.js dependency manifest
    ├── package-lock.json              # Locked dependency versions
    ├── vite.config.js                 # Vite configuration with API proxy to backend
    │
    └── src/
        ├── main.jsx                   # React entry point (BrowserRouter + StrictMode)
        ├── App.jsx                    # Root component with React Router route definitions
        ├── index.css                  # Global design system (CSS custom properties, utilities)
        │
        ├── components/
        │   ├── Layout.jsx             # App shell with sidebar navigation and main content outlet
        │   └── Layout.css             # Sidebar and layout styling with responsive breakpoints
        │
        ├── pages/
        │   ├── Dashboard.jsx          # Live video feed, SSE metrics, violation breakdown, system status
        │   ├── Dashboard.css          # Dashboard grid, metric cards, video player, violation bars
        │   ├── Violations.jsx         # Filterable violation log table with delete and pagination
        │   ├── Violations.css         # Table styling, filter bar, empty states
        │   ├── Analytics.jsx          # Compliance trend chart (AreaChart), violation pie chart
        │   ├── Analytics.css          # Chart containers, summary cards, legends
        │   ├── Evidence.jsx           # Snapshot gallery grid with lightbox modal viewer
        │   ├── Evidence.css           # Grid layout, thumbnail overlays, lightbox modal
        │   ├── Settings.jsx           # Configuration sliders, toggles, and camera source input
        │   └── Settings.css           # Settings sections, range inputs, toggle switches
        │
        └── services/
            └── api.js                 # Centralized Axios API client with all endpoint modules
```

---

# 3. MODULE-LEVEL DEEP DIVE

## 3.1 Backend Core Infrastructure

### 3.1.1 Configuration Module

**File:** `backend/config.py` (116 lines)  
**Primary Responsibility:** Serves as the single source of truth for all configurable system parameters. Loads environment variables via `python-dotenv` at import time (before any other module touches `os.getenv`), defines the SH17 class taxonomy, detection thresholds, pipeline tuning constants, privacy defaults, database paths, snapshot directories, Twilio credentials, and alert cooldowns.

**Key Constants & Their Significance:**

| Constant | Value | Purpose |
|---|---|---|
| `MODEL_PATH` | `backend/models/best.pt` | Absolute path to YOLOv8 weights file |
| `CONFIDENCE_THRESHOLD` | `0.5` | Minimum YOLO detection confidence score |
| `IOU_THRESHOLD` | `0.45` | Non-Maximum Suppression IoU overlap cutoff |
| `FRAME_SIZE` | `640` | Input frame resized to 640×640 for model inference |
| `CLASS_NAMES` | Dict{0..16} | SH17 dataset class index → human-readable name mapping |
| `PPE_CONTAINMENT_THRESHOLD` | `0.3` | Minimum fraction of PPE item area inside Person bbox to qualify as "worn" |
| `HELMET_HEAD_OVERLAP_THRESHOLD` | `0.2` | Minimum IoU between Helmet and Head bbox for confirmed helmet wearing |
| `FALL_ASPECT_RATIO_THRESHOLD` | `1.2` | Person bbox width/height ratio above which fall is suspected |
| `FALL_PERSISTENCE_SECONDS` | `2.0` | Duration (seconds) a fall must persist before confirmed |
| `VIOLATION_PERSISTENCE_SECONDS` | `3.0` | Duration a PPE violation must persist before alert fires |
| `SNAPSHOT_COOLDOWN_SECONDS` | `10.0` | Minimum gap between evidence captures for same track+violation |
| `MAX_QUEUE_SIZE` | `2` | Raw frame queue capacity (small = low latency, drops old frames) |
| `OUTPUT_QUEUE_SIZE` | `4` | Annotated frame buffer (larger = smoother MJPEG stream) |
| `CAMERA_SOURCE` | `0` | Default webcam; can be set to RTSP URL string |
| `TARGET_DISPLAY_FPS` | `24` | MJPEG stream framerate cap |
| `STREAM_JPEG_QUALITY` | `75` | JPEG encoding quality for stream (lower = faster, less bandwidth) |
| `PRIVACY_MODE` | `True` | Default privacy mode state (face blurring enabled) |
| `BLUR_KERNEL_SIZE` | `99` | Gaussian blur kernel size (must be odd; larger = stronger blur) |
| `ALERT_COOLDOWN_SECONDS` | `30` | Minimum gap between repeated Twilio alerts for same event type |

**SH17 Class Map (17 Classes, 0-indexed):**

```
 0: Person          6: Ear             12: Safety-vest
 1: Head            7: Earmuffs        13: Tools
 2: Face            8: Hands           14: Helmet
 3: Glasses         9: Gloves          15: Medical-suit
 4: Face-mask       10: Foot           16: Safety-suit
 5: Face-guard      11: Shoes
```

**Business Logic:** The configuration module uses `load_dotenv()` at module scope (line 10) rather than in `main.py`'s lifespan handler. This is a deliberate design decision documented in the code comments: since `config.py` is imported by many modules at startup (before `main.py` runs), environment variables must be available immediately. The module also auto-creates the `snapshots/` and `models/` directories via `os.makedirs(..., exist_ok=True)` to prevent runtime errors on first launch.

---

### 3.1.2 Database Module

**File:** `backend/database.py` (26 lines)  
**Primary Responsibility:** Establishes the SQLAlchemy database engine, session factory, and provides FastAPI dependency injection for database access.

**Key Components:**

- **`engine`**: SQLAlchemy engine connected to SQLite with `check_same_thread=False` (required for SQLite in multi-threaded applications like FastAPI)
- **`SessionLocal`**: Session factory configured with `autocommit=False` and `autoflush=False` for explicit transaction control
- **`Base`**: Declarative base class for ORM model inheritance
- **`get_db()`**: FastAPI dependency function that yields a database session and ensures cleanup via `finally` block (generator-based dependency injection pattern)
- **`create_tables()`**: Creates all ORM-defined tables idempotently using `Base.metadata.create_all()`. Imports models inside the function to avoid circular import issues.

**Design Note:** The lazy import pattern in `create_tables()` (`from models import Violation, ComplianceLog, SystemSettings`) ensures that model classes are registered with the `Base` metadata before `create_all()` is called, while avoiding circular imports between `database.py` and `models.py`.

---

### 3.1.3 ORM Models

**File:** `backend/models.py` (45 lines)  
**Primary Responsibility:** Defines the three core database tables as SQLAlchemy ORM classes.

**Model: `Violation`** — Records each sustained safety violation detected by the system.

| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | Integer | PK, auto-increment, indexed | Unique violation identifier |
| `type` | String(50) | NOT NULL | Violation category: `'PPE'` or `'FALL'` |
| `description` | Text | NOT NULL | Human-readable description (e.g., "Missing Hardhat") |
| `severity` | String(20) | Default `'HIGH'` | Severity level: `LOW`, `MEDIUM`, `HIGH`, `CRITICAL` |
| `track_id` | Integer | Nullable | ByteTrack assigned person ID for cross-referencing |
| `snapshot_path` | String(500) | Nullable | Filesystem path to the evidence snapshot image |
| `resolved` | Boolean | Default `False` | Whether the violation has been manually resolved |
| `created_at` | DateTime(tz) | Server default `now()` | Timestamp of violation record creation |

**Model: `ComplianceLog`** — Periodic snapshots of the zone compliance score for trend analysis.

| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | Integer | PK, auto-increment, indexed | Unique log entry identifier |
| `score` | Float | NOT NULL | Compliance percentage (0–100) at snapshot time |
| `safe_time` | Float | NOT NULL | Cumulative seconds with zero violations |
| `violation_time` | Float | NOT NULL | Cumulative seconds with active violations |
| `worker_count` | Integer | Default `0` | Number of detected workers at snapshot time |
| `created_at` | DateTime(tz) | Server default `now()` | Snapshot timestamp |

**Model: `SystemSettings`** — Persisted system configuration as a single-row table.

| Column | Type | Default | Description |
|---|---|---|---|
| `id` | Integer (PK) | `1` | Always 1 (single-row pattern) |
| `privacy_mode` | Boolean | `True` | Whether face blurring is enabled |
| `confidence_threshold` | Float | `0.5` | YOLO detection confidence cutoff |
| `fall_ratio_threshold` | Float | `1.2` | Fall detection aspect ratio threshold |
| `violation_persistence` | Float | `3.0` | Seconds before violation is confirmed |
| `camera_source` | String(200) | `'0'` | Camera input (webcam index or RTSP URL) |

**Relationships:** The current schema has no explicit foreign key relationships between tables. Each table is independent — violations reference tracks by `track_id` (an integer from ByteTrack, not a foreign key), and compliance logs are standalone time-series snapshots. This flat schema design prioritizes simplicity and write performance for high-frequency violation logging.

---

### 3.1.4 Pydantic Schemas

**File:** `backend/schemas.py` (89 lines)  
**Primary Responsibility:** Defines Pydantic v2 models for API request/response serialization with automatic validation.

**Key Schemas:**

- **`ViolationOut`**: Response model for violation records. All fields mirror the ORM model with `from_attributes = True` for automatic ORM → Pydantic conversion.
- **`ComplianceOut`**: Response model for historical compliance log entries.
- **`ComplianceCurrent`**: Response model for live compliance data including `active_violations` count (not stored in DB, calculated at runtime).
- **`SettingsOut`**: Response model for system settings retrieval.
- **`SettingsUpdate`**: Request model for partial settings updates. All fields are `Optional` enabling PATCH-like partial updates via a PUT endpoint.
- **`LiveMetrics`**: Schema representing the real-time metrics pushed via SSE, including per-PPE-type violation counts, fall detection flag, privacy mode state, and streaming status.
- **`SnapshotOut`**: Response model for evidence snapshots with `filename`, `violation_type`, `timestamp`, and `url` fields.

---

### 3.1.5 Application Entry Point

**File:** `backend/main.py` (87 lines)  
**Primary Responsibility:** Bootstraps the FastAPI application with CORS middleware, router registration, lifespan management, and health check endpoints.

**Key Functions:**

- **`lifespan(app)`**: Async context manager that handles startup and shutdown. On startup: creates database tables, initializes default `SystemSettings` row if missing. On shutdown: stops the StreamManager pipeline gracefully.
- **`root()`**: GET `/` — returns JSON with app name, version, status, and docs URL.
- **`health_check()`**: GET `/api/health` — returns system health status, stream running flag, and current metrics from the pipeline.

**CORS Configuration:** Configured with `allow_origins=["*"]`, `allow_credentials=True`, `allow_methods=["*"]`, `allow_headers=["*"]` for maximum development flexibility. This allows the Vite dev server (port 5173) to communicate with FastAPI (port 8000) without CORS restrictions.

**Router Registration:** Five routers are mounted with their respective API prefixes:
- `stream.router` → `/api/stream`
- `violations.router` → `/api/violations`
- `compliance.router` → `/api/compliance`
- `snapshots.router` → `/api/snapshots`
- `settings.router` → `/api/settings`

---

## 3.2 AI Services Layer

### 3.2.1 Object Detection Service

**File:** `backend/services/detector.py` (97 lines)  
**Primary Responsibility:** Wraps the YOLOv8 model and ByteTrack tracker, providing a clean interface for running inference on video frames and returning structured detection results.

**Class: `DetectionResult`**
A lightweight dataclass (using `__slots__` for memory efficiency) representing a single detected object:
- `class_id` (int): SH17 class index (0–16)
- `class_name` (str): Human-readable class name looked up from `CLASS_NAMES`
- `confidence` (float): Detection confidence score (0.0–1.0)
- `bbox` (tuple): Bounding box as `(x1, y1, x2, y2)` in pixel coordinates
- `track_id` (int): ByteTrack persistent tracking ID (-1 if not tracked)
- `to_dict()`: Serializes the result to a dictionary for JSON output

**Class: `Detector`**
- **`__init__(model_path)`**: Stores the model path but does NOT load the model (lazy initialization). The `_loaded` flag prevents premature inference calls.
- **`load()`**: Instantiates `YOLO(model_path)` from the Ultralytics library. Catches and logs exceptions gracefully if the model file is missing or corrupted.
- **`detect(frame, conf, iou) → list[DetectionResult]`**: The core inference method.
  - Calls `self.model.track()` with `persist=True` (maintains ByteTrack state across frames), `tracker="bytetrack.yaml"` (tracker configuration), and `verbose=False` (suppresses per-frame console output).
  - Iterates over detected boxes, extracting class ID, confidence, bounding box coordinates, and track ID.
  - Returns an empty list if the model is not loaded (fail-safe behavior).

**Design Decision:** Using `model.track()` instead of `model.predict()` integrates ByteTrack multi-object tracking, providing persistent person IDs across frames. This is essential for the glitch filter (which needs to know if the *same* person has been violating for N seconds) and the evidence locker (which prevents duplicate captures for the same tracked individual).

---

### 3.2.2 PPE Compliance Logic

**File:** `backend/services/ppe_logic.py` (226 lines)  
**Primary Responsibility:** The intellectual core of the system. Implements an absence-based PPE detection strategy: for every detected Person, it checks whether required PPE items (Helmet, Safety Vest, Gloves, Shoes) are present and spatially associated with that person. If an item is NOT found → violation.

**Helper Functions:**

- **`_containment(inner_box, outer_box) → float`**: Calculates the fraction of `inner_box` area that lies within `outer_box`. This metric is preferred over IoU for PPE matching because PPE items (helmets, vests) are much smaller than Person bounding boxes. A small item fully inside a large person would have low IoU but high containment. The formula:
  ```
  containment = intersection_area / inner_box_area
  ```

- **`_iou(box_a, box_b) → float`**: Standard Intersection over Union calculation. Used specifically for Helmet-Head overlap verification where both objects are of similar size.

- **`_is_inside_vertically(inner_box, outer_box, top_fraction) → bool`**: Checks if the center of `inner_box` falls within the top `top_fraction` of `outer_box`. Used for spatial sanity checks (e.g., helmet should be in the upper 40% of the person bounding box).

**Class: `PersonCompliance`**
A result object (using `__slots__`) for a single person:
- `track_id`, `bbox`: Identity and location
- `has_helmet`, `has_vest`, `has_gloves`, `has_shoes`: Boolean PPE status flags
- `is_safe`: True only if ALL PPE items are present (zero violations)
- `violations`: List of violation description strings (e.g., `["Missing Hardhat", "Missing Safety Vest"]`)

**Function: `check_ppe_compliance(detections) → list[PersonCompliance]`**

This is the most algorithmically complex function in the codebase. The step-by-step logic:

1. **Separate detections by class**: Partition all detections into persons, heads, helmets, vests, gloves, and shoes lists.

2. **For each Person, check Helmet** (3-tier verification):
   - Find all Head detections contained within this person's bbox (containment > 0.3)
   - For each Helmet detection:
     - **Tier 1 — Containment check**: Helmet bbox must be ≥30% contained within Person bbox
     - **Tier 2 — Spatial sanity**: Helmet center must be in the top 40% of Person bbox (prevents matching a helmet lying on the ground near a person's feet)
     - **Tier 3 — Head cross-validation**: If a Head was detected inside this person, the Helmet must also overlap the Head (IoU > 0.2). This prevents crediting Person A's helmet to Person B when they are close together. If no Head is detected, falls back to person-level check only.

3. **For each Person, check Safety Vest**:
   - Vest must be ≥30% contained within Person bbox
   - Vest center must be between 15% and 85% of Person height (mid-body spatial sanity)

4. **For each Person, check Gloves**:
   - Simple containment check (≥30% within Person bbox)

5. **For each Person, check Shoes**:
   - Containment check (≥30%) plus spatial sanity: shoe center must be in the lower 40% of Person height

6. **Set `is_safe = len(violations) == 0`** for each person

**Novel Approach:** The absence-based detection strategy combined with containment metrics and spatial zone validation is a significant improvement over naive IoU-based PPE matching. Traditional approaches fail when a helmet on a table near a person triggers a false "wearing helmet" match via IoU overlap.

---

### 3.2.3 Fall Detection

**File:** `backend/services/fall_detector.py` (71 lines)  
**Primary Responsibility:** Detects fallen workers using a bounding box aspect ratio heuristic with temporal persistence to filter out false positives.

**Class: `FallDetector`**

**State:** `_fall_start_times: dict[int, float]` — Maps ByteTrack IDs to the timestamp when the fall posture was first observed.

**Algorithm (`check_falls`):**
1. For each detected Person, calculate `aspect_ratio = width / height`
2. If `aspect_ratio > FALL_ASPECT_RATIO_THRESHOLD` (default 1.2):
   - Person's bounding box is wider than tall → likely horizontal/fallen posture
   - Record the first observation timestamp if not already tracked
   - Calculate `duration = current_time - first_observation_time`
   - Mark as `fallen=True` only if `duration ≥ FALL_PERSISTENCE_SECONDS` (2.0s default)
3. If aspect ratio returns to normal (person stands up):
   - Clear the fall timer for that track ID
4. Clean up stale entries for tracks that no longer appear in detections

**Key Insight:** The 2-second persistence requirement is crucial. Without it, a person bending over to pick something up would trigger a false "man down" alert. The temporal filter ensures only sustained horizontal postures (indicating an actual fall or unconsciousness) trigger alerts.

**Limitations:** This heuristic can produce false positives for workers who are lying down intentionally (e.g., working under equipment) and false negatives for falls where the person remains partially upright (e.g., slumped against a wall).

---

### 3.2.4 Privacy Module

**File:** `backend/services/privacy.py` (97 lines)  
**Primary Responsibility:** Applies GDPR-compliant face anonymization using a 3-tier Gaussian blur strategy prioritizing detection precision.

**Function: `blur_faces(frame, detections) → frame`**

**3-Tier Blur Strategy (highest to lowest precision):**

| Priority | Detection Class | Region | Precision |
|---|---|---|---|
| **Tier 1** | Face (class 2) | Exact Face bounding box | Highest — directly detected face |
| **Tier 2** | Head (class 1) | Head bounding box (if no Face overlaps it) | Medium — slightly larger region |
| **Tier 3** | Person (class 0) | Top 25% of Person bbox (fallback) | Lowest — estimated head region |

**Logic Flow:**
1. Collect all Face bounding boxes → apply Gaussian blur immediately (strongest signal)
2. For each Head bounding box, check if any Face box already overlaps it (using `_overlaps` with 30% containment threshold). If not overlapped → blur the Head region
3. For each Person with no Face or Head detected in their head region → blur the top 25% of the Person bounding box as a last resort

**`_apply_blur(frame, bbox, h, w)`**: Clips the bounding box to frame boundaries, extracts the ROI, applies `cv2.GaussianBlur` with kernel size 99 and sigma 30, then writes the blurred region back into the frame in-place.

**Design Rationale:** The 3-tier approach ensures that faces are always blurred even when the Face detector misses (which happens at oblique angles, with face masks, or at distance). The SH17 dataset's multi-class annotation enables this layered fallback, which is a significant privacy improvement over single-class face-only approaches.

---

### 3.2.5 Compliance Score Calculator

**File:** `backend/services/compliance_score.py` (91 lines)  
**Primary Responsibility:** Calculates a continuously updated zone-based shift compliance percentage.

**Class: `ComplianceScoreCalculator`**

**Formula:**
```
Score = (safe_time / (safe_time + violation_time)) × 100
```

**State (thread-safe via `threading.Lock`):**
- `_safe_time`: Cumulative seconds with all workers in compliance
- `_violation_time`: Cumulative seconds with ANY active violation
- `_last_update`: Timestamp of last `update()` call (for delta calculation)
- `_worker_count`: Current number of detected workers

**Method: `update(worker_count, has_violations)`**
- Called on every processed frame by the Consumer thread
- Calculates `delta = now - last_update` (inter-frame time interval)
- If `worker_count > 0` (workers present in zone):
  - If `has_violations`: `violation_time += delta`
  - Else: `safe_time += delta`
- If no workers are present, time is not counted (avoids 100% compliance on empty frames)

**Thread Safety:** All property accessors (`score`, `safe_time`, `violation_time`, `worker_count`) and the `update()` method acquire the lock, ensuring consistent reads from the SSE metrics endpoint while the Consumer thread writes simultaneously.

---

### 3.2.6 Smart Glitch Filter

**File:** `backend/services/glitch_filter.py` (75 lines)  
**Primary Responsibility:** Implements temporal persistence logic to prevent false alarms from camera glitches, motion blur, partial occlusions, and momentary misdetections.

**Class: `GlitchFilter`**

**State:** `_active_violations: dict[tuple(track_id, violation_type), float]` — Maps each `(person_track_id, violation_description)` pair to the timestamp when the violation was first observed.

**Method: `update(track_id, violation_type, is_violating) → bool`**
- If `is_violating = True`:
  - First observation: record timestamp, return `False` (not yet confirmed)
  - Subsequent observations: calculate elapsed time, return `True` only if `elapsed ≥ persistence_seconds`
- If `is_violating = False`: remove the tracking entry (violation resolved), return `False`

**Method: `cleanup_stale(active_track_ids, max_stale_seconds=10.0)`**
- Removes entries for tracks that are no longer detected and have been stale for over 10 seconds. This prevents memory leaks when workers exit the camera frame.

**Why This Matters:** Without the glitch filter, a single frame where YOLO fails to detect a helmet (due to motion blur, partial occlusion, or a low confidence score) would immediately trigger a violation alert. With 24+ FPS processing, this would generate hundreds of false alerts per minute. The 3-second persistence window ensures only sustained, real violations generate alerts.

---

### 3.2.7 Evidence Locker

**File:** `backend/services/evidence_locker.py` (104 lines)  
**Primary Responsibility:** Automatically captures high-resolution annotated JPEG snapshots when sustained violations are confirmed, building a tamper-resistant photographic evidence trail.

**Class: `EvidenceLocker`**

**State (thread-safe):** `_last_capture: dict[tuple(track_id, violation_type), float]` — Cooldown tracker to prevent excessive captures of the same ongoing violation.

**Method: `can_capture(track_id, violation_type) → bool`**
- Returns `True` if at least `SNAPSHOT_COOLDOWN_SECONDS` (10s) have elapsed since the last capture for this specific track+violation combination.

**Method: `capture(frame, track_id, violation_type, bbox) → str|None`**
- Creates an annotated copy of the frame (does not modify the original)
- Draws a red bounding box around the violating person
- Adds text label: `"VIOLATION: {type} [ID:{track_id}]"`
- Generates a filename: `{violation_type}_tid{track_id}_{YYYYMMDD_HHMMSS}.jpg`
- Saves to the `snapshots/` directory at 95% JPEG quality
- Returns the full file path on success, `None` on failure

**Filename Convention:** Example: `missing_hardhat_tid5_20260405_143022.jpg`. This naming scheme encodes the violation type, tracked person ID, and exact timestamp, enabling:
- Chronological sorting by filesystem
- Quick visual identification by filename
- Parsing by the Snapshots router for API display

---

### 3.2.8 Twilio Alert Service

**File:** `backend/services/twilio_alerts.py` (356 lines)  
**Primary Responsibility:** Dispatches WhatsApp/SMS safety alerts to designated safety officers with evidence image attachments, delivery verification, and comprehensive error diagnostics.

**Class: `TwilioAlerter`** (Singleton via module-level `get_alerter()`)

**Initialization:**
- Validates all four Twilio credentials (`ACCOUNT_SID`, `AUTH_TOKEN`, `FROM_NUMBER`, `TO_NUMBER`)
- Initializes the Twilio REST client
- Logs masked credentials for security audit
- Warns about WhatsApp Sandbox limitations (24-hour session windows)

**Method: `send_alert(event_type, description, snapshot_path, zone) → bool`**
- Currently disabled (returns `False` with a log entry) as per user configuration
- When enabled: applies cooldown check, builds a formatted message with emoji-coded severity, dispatches via Twilio, and spawns a background thread for delivery verification

**Method: `_verify_delivery(sid, event_key, description, zone)`**
- Polls the Twilio API 10 seconds after dispatch to check actual delivery status
- Logs success (`delivered`, `read`, `sent`) or failure with actionable error explanations
- On error 63019 (recipient not opted-in): automatically resets the cooldown so retry is possible after the user re-joins the sandbox

**Method: `verify_sandbox() → bool`**
- CLI-accessible verification tool: sends a test message and waits 15 seconds for delivery confirmation
- Run via: `python -m services.twilio_alerts`

**Error Diagnostics:** Built-in error code dictionary provides actionable fix instructions for common Twilio errors (63019: not opted-in, 63016: invalid format, 21211/21214: invalid numbers).

**Message Format:**
```
🚨 SafeGuard AI – CRITICAL ALERT
───────────────────
Event    : Man Down – Worker Fallen
Detail   : Worker fallen in Zone A
Location : Zone A
Time     : 2026-04-05 14:30:22
───────────────────
Immediate action required in Zone A.
```

---

## 3.3 Video Processing Pipeline

### 3.3.1 Frame Producer

**File:** `backend/pipeline/producer.py` (67 lines)  
**Primary Responsibility:** Dedicated daemon thread for capturing video frames from a webcam or RTSP IP camera and pushing them into a shared queue for the Consumer.

**Class: `FrameProducer(threading.Thread)`**

**Constructor Parameters:**
- `source`: Webcam index (int) or RTSP URL (string)
- `frame_queue`: Shared `queue.Queue` for passing frames to the Consumer

**Capture Loop (`run()`):**
1. Determines if source is a webcam index (numeric string → `int`) or RTSP URL (string)
2. Opens `cv2.VideoCapture(src)` with `CAP_PROP_BUFFERSIZE=1` to prevent OpenCV's internal frame buffering (which would add latency)
3. Enters continuous capture loop:
   - `cap.read()` → captures one frame
   - Resizes frame to `FRAME_SIZE×FRAME_SIZE` (640×640) for YOLO model input
   - **Zero-latency queue strategy:** If queue is full, drops the oldest frame (`get_nowait()`) before inserting the new one. This ensures the Consumer always processes the MOST RECENT frame, never stale ones.
4. On thread stop signal: releases the OpenCV capture object

**Design Insight:** The zero-latency queue strategy (MAX_QUEUE_SIZE=2) means the system always displays near-real-time video, even if the Consumer thread processes frames slower than the camera captures them. The trade-off is that some frames are dropped, but for safety monitoring, seeing the latest frame is far more important than seeing every frame.

---

### 3.3.2 Frame Consumer (Core AI Pipeline)

**File:** `backend/pipeline/consumer.py` (304 lines)  
**Primary Responsibility:** The central orchestration point that pulls raw frames, runs the complete AI inference pipeline, generates annotated output frames, and manages all live metrics. This is the largest and most complex file in the backend.

**Class: `FrameConsumer(threading.Thread)`**

**Sub-services initialized in constructor:**
- `FallDetector()` — Fall detection engine
- `ComplianceScoreCalculator()` — Shift compliance tracker
- `GlitchFilter()` — Temporal persistence filter
- `EvidenceLocker()` — Snapshot capture engine
- `get_alerter()` — Twilio alert dispatcher (singleton reference)

**10-Step Processing Pipeline (`_process_frame`):**

| Step | Operation | Service | Output |
|---|---|---|---|
| 1 | Run YOLO detection + ByteTrack tracking | `Detector.detect()` | `list[DetectionResult]` |
| 2 | Check PPE compliance per person | `check_ppe_compliance()` | `list[PersonCompliance]` |
| 3 | Check for fallen workers | `FallDetector.check_falls()` | `list[dict]` with fall status |
| 4 | Filter through glitch filter | `GlitchFilter.update()` | `list[dict]` confirmed violations |
| 5 | Clean up stale tracks | `GlitchFilter.cleanup_stale()` | Memory cleanup |
| 6 | Update compliance score | `ComplianceScoreCalculator.update()` | Score percentage |
| 7 | Capture evidence snapshots | `EvidenceLocker.capture()` | JPEG files on disk |
| 8 | Apply face blurring (if privacy mode) | `blur_faces()` | Modified frame |
| 9 | Draw color-coded annotations | `_draw_annotations()` | Annotated frame |
| 10 | Update live metrics dictionary | Thread-safe dict update | SSE-ready metrics |

**Async Evidence Capture (`_async_capture_and_alert`):**
For each confirmed violation, if the evidence locker's cooldown allows, a new daemon thread is spawned to:
1. Save the annotated snapshot to disk
2. Push the violation data to `db_violation_queue` for async DB write
3. Fire a Twilio alert with the snapshot attachment

This offloading prevents disk I/O from blocking the video processing loop.

**Annotation Drawing (`_draw_annotations`):**
- **Safe persons:** Green bounding box with "SAFE [ID:X]" label
- **Unsafe persons:** Red bounding box with "UNSAFE: Missing Hardhat, Missing Vest [ID:X]"
- **Fallen workers:** Thick red box with "MAN DOWN! [X.Xs]" and duration counter
- **PPE items (helmets, vests):** Yellow thin boxes with class name labels
- **HUD Overlay:** Safety score percentage (color-coded green/orange/red), worker count, active violation count

---

### 3.3.3 Stream Manager (Singleton Orchestrator)

**File:** `backend/pipeline/stream_manager.py` (251 lines)  
**Primary Responsibility:** Thread-safe singleton that manages the complete lifecycle of the Producer-Consumer pipeline, provides access to output frames and metrics, and runs the background database writer.

**Singleton Pattern:** Implements `__new__` with a class-level `threading.Lock` to guarantee exactly one instance. The `_initialized` flag prevents re-initialization on subsequent `StreamManager()` calls.

**Key Methods:**

- **`start(camera_source, privacy_mode)`**: Loads YOLO model (if not loaded), clears queues, spawns Producer thread, Consumer thread, and DB writer thread. Converts numeric string sources to int for OpenCV.

- **`stop()`**: Signals all threads to stop, joins them with 3-second timeout to prevent hangs, releases resources.

- **`restart(camera_source, privacy_mode)`**: Convenience method: stop → 500ms pause (camera release) → start.

- **`generate_frames_async()`**: Async generator for MJPEG streaming. Uses `asyncio.sleep()` (non-blocking) instead of `time.sleep()` (blocking) so the FastAPI event loop remains responsive. Yields blank "Waiting for frames..." placeholder when no frame is available.

- **`_db_writer_loop()`**: Background thread that continuously dequeues from `Consumer.db_violation_queue` and writes `Violation` ORM objects to SQLite via a fresh `SessionLocal()` per write. Uses 2-second timeouts to allow graceful shutdown.

- **`set_privacy_mode(enabled)`**: Propagates privacy mode changes to the running Consumer thread at runtime (no restart needed).

- **`reset_compliance()`**: Resets the compliance score calculator (e.g., at shift change boundary).

---

## 3.4 REST API Routers

### 3.4.1 Stream Router

**File:** `backend/routers/stream.py` (78 lines)  
**Prefix:** `/api/stream`

| Method | Endpoint | Description |
|---|---|---|
| GET | `/video` | MJPEG video stream (multipart/x-mixed-replace) |
| GET | `/metrics` | SSE endpoint pushing JSON metrics every 500ms |
| POST | `/start` | Start pipeline with optional `camera_source` and `privacy_mode` params |
| POST | `/stop` | Stop the pipeline gracefully |
| GET | `/status` | Current pipeline status, metrics, and compliance snapshot |

**Implementation Notes:**
- `/video` returns 503 if stream is not running
- `/metrics` uses an async generator with `request.is_disconnected()` check for clean SSE teardown
- All endpoints obtain the StreamManager singleton via `StreamManager()`

---

### 3.4.2 Violations Router

**File:** `backend/routers/violations.py` (80 lines)  
**Prefix:** `/api/violations`

| Method | Endpoint | Description |
|---|---|---|
| GET | `/` | Paginated list (skip, limit, type filter), newest first |
| GET | `/count` | Total violation count (with optional type filter) |
| GET | `/recent` | Most recent N violations (default 10) |
| GET | `/{id}` | Single violation by ID (404 if not found) |
| DELETE | `/{id}` | Delete a violation record |

---

### 3.4.3 Compliance Router

**File:** `backend/routers/compliance.py` (74 lines)  
**Prefix:** `/api/compliance`

| Method | Endpoint | Description |
|---|---|---|
| GET | `/current` | Live compliance score from running pipeline |
| GET | `/history` | Historical compliance log entries (paginated) |
| POST | `/snapshot` | Manually save current compliance state to DB |
| POST | `/reset` | Reset compliance calculator (shift change) |

---

### 3.4.4 Snapshots Router

**File:** `backend/routers/snapshots.py` (86 lines)  
**Prefix:** `/api/snapshots`

| Method | Endpoint | Description |
|---|---|---|
| GET | `/` | List all evidence images with parsed metadata |
| GET | `/file/{filename}` | Serve a snapshot image file (FileResponse) |
| GET | `/count` | Total number of snapshot files |
| DELETE | `/{filename}` | Delete a snapshot file from disk |

**Filename Parsing Logic:** Extracts `violation_type` and `timestamp` from filenames like `missing_hardhat_tid5_20260405_143022.jpg` by splitting on `_tid` and parsing the datetime suffix.

---

### 3.4.5 Settings Router

**File:** `backend/routers/settings.py` (60 lines)  
**Prefix:** `/api/settings`

| Method | Endpoint | Description |
|---|---|---|
| GET | `/` | Get current system settings |
| PUT | `/` | Update settings (partial update via optional fields) |

**Live Propagation:** When `privacy_mode` is updated, the router immediately calls `StreamManager.set_privacy_mode()` to apply the change to the running pipeline without requiring a restart.

---

## 3.5 Frontend Application

### 3.5.1 Application Shell & Design System

**Entry Point:** `frontend/src/main.jsx` — Renders `<App>` inside `<BrowserRouter>` and `<React.StrictMode>`.

**Routing:** `frontend/src/App.jsx` — Defines five client-side routes within a `<Layout>` wrapper:
- `/` → Dashboard (index route)
- `/violations` → Violations log
- `/analytics` → Charts and analytics
- `/evidence` → Evidence locker gallery
- `/settings` → System configuration

**Layout Component:** `frontend/src/components/Layout.jsx` (67 lines) — Fixed left sidebar (240px) with icon+text navigation items using `NavLink` from React Router (active state highlighting with blue accent border). Footer shows "System Active" with a pulsing animation. Responsive: collapses to icon-only (68px) below 768px viewport width.

**Global Design System:** `frontend/src/index.css` (336 lines) — Comprehensive CSS custom properties design system featuring:
- **Color Palette:** Dark theme (`#0a0e17` primary bg) with blue, cyan, green, red, orange, purple accents
- **Glassmorphism:** `.glass-card` class with `backdrop-filter: blur(12px)` and semi-transparent backgrounds
- **Typography:** Inter font family (300–800 weights) from Google Fonts
- **Badges:** Color-coded status indicators (`.badge-safe`, `.badge-danger`, `.badge-warning`, `.badge-info`)
- **Buttons:** Gradient-filled with glow shadows and hover lift effects
- **Animations:** `pulse-danger`, `pulse-dot`, `shimmer`, `fadeIn` keyframes
- **Forms:** Styled inputs with blue focus ring glow
- **Toggle Switch:** Custom CSS-only toggle switch component
- **Data Table:** Striped table with hover highlighting
- **Scrollbar:** Thin custom styled scrollbar (6px width)

### 3.5.2 API Client

**File:** `frontend/src/services/api.js` (64 lines)  
**Primary Responsibility:** Centralized Axios HTTP client with organized endpoint modules.

**Architecture:** Creates a base Axios instance with `/api` base URL and 10-second timeout. Exports five named API modules:

| Module | Endpoints |
|---|---|
| `streamAPI` | `getVideoURL()`, `startStream()`, `stopStream()`, `getStatus()` |
| `violationsAPI` | `getAll()`, `getRecent()`, `getCount()`, `getById()`, `delete()` |
| `complianceAPI` | `getCurrent()`, `getHistory()`, `saveSnapshot()`, `reset()` |
| `snapshotsAPI` | `getAll()`, `getImageURL()`, `getCount()`, `delete()` |
| `settingsAPI` | `get()`, `update()` |

### 3.5.3 Dashboard Page

**File:** `frontend/src/pages/Dashboard.jsx` (304 lines)  
**Primary Responsibility:** The main monitoring interface showing live video, real-time metrics, violation breakdown, and system status.

**Key Features:**
- **SSE Connection:** Opens `EventSource` to `/api/stream/metrics` on mount with auto-reconnect (3-second retry on error). Parsed JSON updates all metric state variables at 500ms intervals.
- **4 Metric Cards:** Active Workers (blue), Safety Score (color-coded green/orange/red with SVG ring chart), Active Violations (red), Privacy Mode (orange toggle display)
- **Live Video Feed:** MJPEG stream rendered via `<img src="/api/stream/video">` with error handling
- **Violation Breakdown:** 5 horizontal bar charts showing per-type violation counts (Hardhat, Vest, Gloves, Shoes, Fall) with proportional fill widths
- **System Status Card:** Stream status, Privacy mode, Detection model, Tracker badges
- **Fall Alert Banner:** Animated pulse-danger red banner when `fall_detected=true` with "MAN DOWN DETECTED" emergency message

### 3.5.4 Violations Page

**File:** `frontend/src/pages/Violations.jsx` (168 lines)  
**Primary Responsibility:** Filterable, paginated violation log with type-specific icons, severity badges, and delete capability.

**Features:**
- **Filter Bar:** ALL / PPE / FALL quick toggle buttons
- **Data Table:** Type (with icon), Description, Severity (color badge), Track ID, Timestamp, Evidence indicator, Delete button
- **Auto-Polling:** Refreshes every 10 seconds via `setInterval`
- **Empty State:** Shield-check icon with "No violations found" message

### 3.5.5 Analytics Page

**File:** `frontend/src/pages/Analytics.jsx` (207 lines)  
**Primary Responsibility:** Data visualization dashboard with compliance trends and violation distribution charts.

**Charts (Recharts library):**
- **Compliance Score Trend:** AreaChart with blue gradient fill, showing historical compliance scores over time
- **Violation Distribution:** Donut PieChart (inner radius 60, outer 100) with red (PPE) and orange (Fall) segments
- **Summary Cards:** Current Score, Safe Time, Violation Time, Total Violations
- **Save Snapshot Button:** Triggers `complianceAPI.saveSnapshot()` to persist current data point for historical tracking

### 3.5.6 Evidence Page

**File:** `frontend/src/pages/Evidence.jsx` (118 lines)  
**Primary Responsibility:** Visual gallery of captured violation snapshots with lightbox viewer.

**Features:**
- **Grid Layout:** Responsive grid of evidence cards with thumbnail images
- **Thumbnail Overlay:** Hover overlay with "View" icon for expanding
- **Lightbox Modal:** Full-size image viewer with violation type badge, filename, and timestamp
- **Lazy Loading:** Images use `loading="lazy"` attribute for performance
- **Delete Capability:** Per-snapshot delete via trash icon button

### 3.5.7 Settings Page

**File:** `frontend/src/pages/Settings.jsx` (206 lines)  
**Primary Responsibility:** System configuration interface with real-time parameter adjustment.

**Configuration Sections:**
1. **Privacy & Compliance:** Toggle switch for Privacy Mode (GDPR face blurring)
2. **Detection Parameters:** Confidence Threshold (0.1–0.95 range slider), Fall Detection Ratio (0.8–2.0 range slider)
3. **Alert Timing:** Violation Persistence duration (1–10 seconds range slider)
4. **Camera Configuration:** Text input for camera source (webcam index or RTSP URL)

**UX Features:**
- **Save/Reset:** Save button with loading/success states ("Saving..." → "✓ Saved!"), Reset Defaults button
- **Descriptive Labels:** Each setting includes a detailed explanation of what the parameter does and its impact

---

# 4. DATA FLOW & STATE MANAGEMENT

## 4.1 Data Lifecycle: From Camera to Database

The primary data object in SafeGuard AI is a **video frame** that undergoes a complete transformation pipeline:

```
Camera → Raw Frame → Resized Frame → YOLO Detections → PPE Analysis
→ Fall Analysis → Glitch Filtering → Confirmed Violation
→ [Evidence Snapshot] → [Database Record] → [Twilio Alert]
→ Annotated Frame → MJPEG Stream → Dashboard <img>
```

**Detailed Flow:**

1. **Capture:** `FrameProducer` reads from `cv2.VideoCapture` → raw BGR frame
2. **Resize:** Frame resized to 640×640 pixels for model input normalization
3. **Queue Transfer:** Frame pushed to `raw_queue` (bounded, 2 slots, drop-oldest)
4. **Detection:** `Detector.detect()` runs YOLOv8 inference → `list[DetectionResult]` with class IDs, bounding boxes, confidence scores, and ByteTrack IDs
5. **PPE Analysis:** `check_ppe_compliance()` maps each Person to their PPE status → `list[PersonCompliance]`
6. **Fall Analysis:** `FallDetector.check_falls()` analyzes Person aspect ratios → fall status per track
7. **Glitch Filter:** Each violation passes through `GlitchFilter.update()` — only violations persisting ≥3 seconds become "confirmed"
8. **Evidence Capture (async):** Confirmed violations trigger `EvidenceLocker.capture()` on a separate thread → JPEG file saved to `snapshots/`
9. **DB Write (async):** Violation data pushed to `db_violation_queue` → `_db_writer_loop` writes `Violation` ORM object to SQLite
10. **Twilio Alert (async):** `TwilioAlerter.send_alert()` dispatches WhatsApp message with snapshot URL
11. **Privacy Blur:** If enabled, `blur_faces()` applies 3-tier Gaussian blur to face regions
12. **Annotation:** `_draw_annotations()` renders color-coded bounding boxes, labels, and HUD overlay
13. **Output Queue:** Annotated frame pushed to `output_queue` (bounded, 4 slots, drop-oldest)
14. **MJPEG Stream:** `generate_frames_async()` JPEG-encodes frames and yields as multipart HTTP response
15. **Browser Render:** Dashboard's `<img src="/api/stream/video">` displays the live annotated feed

## 4.2 State Management

**Frontend State Architecture:** React local component state (`useState` hooks) — no global state management library (Redux, Context API, etc.) is used.

| Page | State Variables | Update Mechanism |
|---|---|---|
| Dashboard | `metrics`, `isStreaming`, `streamError` | SSE (`EventSource`) + user actions |
| Violations | `violations`, `filter`, `loading`, `totalCount` | Polling (10s interval) + user actions |
| Analytics | `complianceHistory`, `violationStats`, `currentScore` | Polling (15s interval) |
| Evidence | `snapshots`, `loading`, `selectedImage` | Polling (15s interval) + user actions |
| Settings | `settings`, `saving`, `saved` | On-demand fetch + user save action |

**Backend State:**
- **In-Memory (volatile):** Consumer metrics dict, GlitchFilter violation tracking, FallDetector fall timers, ComplianceScoreCalculator cumulative times, EvidenceLocker capture cooldowns
- **Persistent (SQLite):** Violation records, ComplianceLog snapshots, SystemSettings configuration
- **File System:** Evidence snapshot JPEG images, YOLO model weights, alert log file

## 4.3 Database Schema

```
┌──────────────────────┐     ┌──────────────────────┐     ┌──────────────────────┐
│     violations       │     │   compliance_logs    │     │   system_settings    │
├──────────────────────┤     ├──────────────────────┤     ├──────────────────────┤
│ id         INTEGER PK│     │ id         INTEGER PK│     │ id         INTEGER PK│
│ type       VARCHAR(50│     │ score      FLOAT     │     │ privacy_mode BOOLEAN │
│ description TEXT     │     │ safe_time  FLOAT     │     │ confidence   FLOAT   │
│ severity   VARCHAR(20│     │ violation_ FLOAT     │     │ fall_ratio   FLOAT   │
│ track_id   INTEGER   │     │ worker_cnt INTEGER   │     │ violation_   FLOAT   │
│ snapshot_  VARCHAR   │     │ created_at DATETIME  │     │ camera_src VARCHAR   │
│ resolved   BOOLEAN   │     └──────────────────────┘     └──────────────────────┘
│ created_at DATETIME  │
└──────────────────────┘
```

**Relationships:** No foreign keys. All three tables are independent. This is intentional:
- `violations` grows unboundedly with every detected violation
- `compliance_logs` grows only when manually snapshotted
- `system_settings` is always a single row (id=1)

---

# 5. ALGORITHMIC INNOVATIONS & METHODOLOGY

## 5.1 Core Algorithms

### 5.1.1 Multi-Class Object Detection (YOLOv8n)
- **Architecture:** YOLOv8 Nano — single-stage anchor-free object detector with CSPDarknet backbone, FPN+PAN neck, and decoupled detection head
- **Training Dataset:** SH17 PPE Detection Dataset with 17 fine-grained classes covering body parts and PPE items
- **Inference:** Single forward pass producing bounding boxes, class probabilities, and confidence scores simultaneously
- **Post-processing:** Non-Maximum Suppression (NMS) with IoU threshold 0.45 to eliminate duplicate detections

### 5.1.2 Multi-Object Tracking (ByteTrack)
- **Purpose:** Assigns persistent integer IDs to detected persons across consecutive frames
- **Algorithm:** ByteTrack's key innovation is tracking ALL detection boxes (including low-confidence ones) by matching every detection to existing tracks using IoU-based association, then using Kalman filter prediction for occluded objects
- **Configuration:** `bytetrack.yaml` with `persist=True` for frame-to-frame state retention

### 5.1.3 Absence-Based PPE Compliance Detection
- **Innovation:** Instead of training a binary classifier ("helmet / no helmet"), the system detects PPE items independently and uses spatial reasoning to determine which person is wearing which item
- **Key Metrics:** Containment ratio (asymmetric, better than IoU for size-mismatched objects), spatial zone validation (helmet must be in top 40%, vest in middle 15-85%, shoes in bottom 40%)
- **Multi-tier Helmet Verification:** Person containment → spatial zone → head cross-validation

### 5.1.4 Temporal Persistence Filtering
- **Problem:** Individual frame detections are noisy — helmets may not be detected in 1-2 frames due to motion blur, occlusion, or low confidence
- **Solution:** All violations must persist for ≥3 consecutive seconds before being confirmed
- **Implementation:** Hash map keyed by (track_id, violation_type) storing first-observation timestamps

### 5.1.5 Aspect Ratio Fall Detection
- **Heuristic:** `width / height > 1.2` indicates a horizontal person (likely fallen)
- **Temporal Gate:** Must persist for ≥2 seconds to filter out bending/crouching
- **Track Awareness:** Uses ByteTrack IDs to maintain per-person fall timers

## 5.2 Performance Optimizations

1. **Frame Queue Drop Strategy:** Oldest frames are dropped when queues are full, ensuring the system always processes the most recent frame rather than building up latency
2. **Async Database Writes:** Violations are queued and written by a dedicated thread, preventing disk I/O from blocking video inference
3. **Async Evidence Capture:** Snapshot JPEG encoding and file writes are offloaded to short-lived daemon threads
4. **OpenCV Buffer Minimization:** `CAP_PROP_BUFFERSIZE=1` prevents OpenCV from buffering frames internally
5. **JPEG Quality Trade-off:** Stream uses 75% JPEG quality (configurable) balancing visual clarity with bandwidth and encoding speed
6. **`__slots__` Usage:** Detection result and compliance result classes use `__slots__` for reduced memory footprint and faster attribute access
7. **Non-Blocking Async Streaming:** `generate_frames_async()` uses `asyncio.sleep()` instead of blocking `time.sleep()`, keeping the FastAPI event loop free for SSE and REST calls
8. **YOLOv8 Nano:** The smallest YOLO variant, optimized for edge devices with ~3.2M parameters, enabling real-time inference on CPU

## 5.3 Novelty / Research Value

1. **Integrated Multi-Modal Safety System:** Combines PPE detection, fall detection, compliance scoring, privacy preservation, and alert dispatch in a single unified pipeline — most existing systems address only one aspect
2. **Absence-Based Detection with Spatial Reasoning:** Novel approach to PPE compliance that uses containment ratios and anatomical zone validation rather than binary classification
3. **3-Tier Privacy Preservation:** Hierarchical face blurring strategy (Face → Head → Person fallback) ensures GDPR compliance even when primary face detection fails
4. **Temporal Persistence as False Alarm Suppression:** The glitch filter concept is applicable to any noisy detection system and provides a research-worthy approach to improving precision without model retraining
5. **Evidence Chain Automation:** End-to-end automated evidence capture with annotated snapshots, database logging, and instant mobile alerts creates a complete audit trail suitable for regulatory compliance
6. **Zone-Based Compliance Scoring:** Time-weighted compliance metric that accounts for worker presence, violation duration, and shift boundaries

---

# 6. SECURITY, LIMITATIONS & FUTURE SCOPE

## 6.1 Security Implementations

| Aspect | Implementation | Assessment |
|---|---|---|
| **GDPR Privacy** | Real-time face blurring with 3-tier fallback | ✅ Strong — configurable, always-on option |
| **Credential Management** | `.env` file with `python-dotenv`, `.gitignore` exclusion | ✅ Standard practice |
| **Credential Masking** | Twilio SID masked in logs (`ACxxxx...xxxx`) | ✅ Good — prevents leakage |
| **CORS** | `allow_origins=["*"]` | ⚠️ Development only — must be restricted for production |
| **Authentication** | None | ❌ No auth on any API endpoint |
| **Authorization** | None | ❌ No role-based access control |
| **Input Validation** | Pydantic schemas validate API inputs | ✅ Automatic type/range validation |
| **SQL Injection** | SQLAlchemy ORM (parameterized queries) | ✅ Protected by design |
| **Path Traversal** | Snapshot filenames are generated server-side | ✅ User input not directly used in file paths |
| **Rate Limiting** | Alert cooldowns (30s) and snapshot cooldowns (10s) | ✅ Prevents alert storms |
| **HTTPS** | Not enforced | ⚠️ Must be added for production (especially for Twilio media URLs) |

## 6.2 Current Limitations & Bottlenecks

### Technical Limitations
1. **Single Camera:** Only one video source can be processed at a time. No multi-camera orchestration or zone switching.
2. **SQLite Scalability:** SQLite is not suitable for high-concurrency production workloads. Under heavy violation logging (many workers, many violations), write contention could cause performance issues.
3. **No GPU Acceleration:** YOLOv8n runs on CPU by default. While fast enough for single-camera real-time, it limits scalability to multiple streams.
4. **No Model Hot-Reloading:** Changing the YOLO model requires a full pipeline restart.
5. **No Authentication:** Any client on the network can access the dashboard, start/stop the stream, delete violations, and change settings. Critical for production deployment.
6. **No WebSocket for Metrics:** Uses SSE (unidirectional) rather than WebSocket (bidirectional). Prevents the dashboard from pushing commands without separate REST calls.
7. **Memory Growth:** `GlitchFilter` and `EvidenceLocker` track entries by (track_id, violation_type) tuples. While stale cleanup exists, edge cases (e.g., rapidly cycling track IDs) could cause slow memory growth.

### Algorithmic Limitations
1. **Fall Detection Heuristic:** The aspect ratio method produces false positives for workers lying down intentionally and false negatives for seated falls or falls against walls.
2. **Occlusion Handling:** When workers overlap or are partially behind objects, PPE detection accuracy degrades significantly because spatial containment checks may misassign PPE items.
3. **Night/Low-Light:** The SH17-trained model has not been validated for low-light industrial environments. Detection confidence likely drops significantly.
4. **PPE Color Sensitivity:** The model may struggle with non-standard PPE colors (e.g., black safety vests, non-reflective helmets) not well-represented in the SH17 dataset.
5. **No Action Recognition:** The system cannot distinguish between a fallen worker and someone intentionally lying on the ground (e.g., working under equipment).

## 6.3 Future Roadmap

### Short-term (Next Release)
- [ ] Add JWT-based authentication with role-based access (Admin, Viewer, Safety Officer)
- [ ] Restrict CORS to specific frontend origins
- [ ] Add HTTPS/TLS termination guide (nginx reverse proxy)
- [ ] Implement WebSocket for bidirectional dashboard communication
- [ ] Add per-worker violation history page with timeline visualization

### Medium-term (3-6 Months)
- [ ] Multi-camera support with camera registry and zone mapping
- [ ] PostgreSQL migration for production scalability
- [ ] GPU inference support (CUDA/TensorRT) for multi-stream processing
- [ ] Automated shift-based compliance report generation (PDF export)
- [ ] Mobile-responsive PWA dashboard for on-site supervisors
- [ ] Custom PPE requirements per zone (e.g., Zone A: helmet+vest, Zone B: full body suit)
- [ ] Historical replay: timestamp-indexed video recording with violation markers

### Long-term (Research Directions)
- [ ] Pose estimation integration (MediaPipe/OpenPose) for improved fall detection and ergonomic hazard identification
- [ ] Anomaly detection for unusual movement patterns (stumbling, weaving — potential intoxication indicators)
- [ ] Thermal camera fusion for heat stress detection in extreme environments
- [ ] Edge deployment optimization (ONNX/TensorRT quantization for Jetson Nano/Raspberry Pi)
- [ ] Federated learning: multi-site model improvement without centralizing privacy-sensitive video data
- [ ] LLM-powered incident report generation from violation evidence and compliance logs
- [ ] Sound classification integration (machinery anomalies, breaking glass, shouts for help)

---

# 7. APPENDICES

## 7.1 API Endpoint Summary

| Router | Method | Endpoint | Description |
|---|---|---|---|
| Stream | GET | `/api/stream/video` | MJPEG video stream |
| Stream | GET | `/api/stream/metrics` | SSE real-time metrics |
| Stream | POST | `/api/stream/start` | Start pipeline |
| Stream | POST | `/api/stream/stop` | Stop pipeline |
| Stream | GET | `/api/stream/status` | Pipeline status |
| Violations | GET | `/api/violations/` | List violations (paginated) |
| Violations | GET | `/api/violations/count` | Violation count |
| Violations | GET | `/api/violations/recent` | Recent violations |
| Violations | GET | `/api/violations/{id}` | Get single violation |
| Violations | DELETE | `/api/violations/{id}` | Delete violation |
| Compliance | GET | `/api/compliance/current` | Live compliance score |
| Compliance | GET | `/api/compliance/history` | Historical compliance logs |
| Compliance | POST | `/api/compliance/snapshot` | Save compliance snapshot |
| Compliance | POST | `/api/compliance/reset` | Reset compliance |
| Snapshots | GET | `/api/snapshots/` | List evidence snapshots |
| Snapshots | GET | `/api/snapshots/file/{name}` | Serve snapshot image |
| Snapshots | GET | `/api/snapshots/count` | Snapshot count |
| Snapshots | DELETE | `/api/snapshots/{name}` | Delete snapshot |
| Settings | GET | `/api/settings/` | Get settings |
| Settings | PUT | `/api/settings/` | Update settings |
| Health | GET | `/api/health` | System health check |
| Root | GET | `/` | App info |

## 7.2 Environment Variables

| Variable | Example Value | Description |
|---|---|---|
| `TWILIO_ACCOUNT_SID` | `ACxxxxxxxxxxxxxxxx` | Twilio account SID |
| `TWILIO_AUTH_TOKEN` | `your_auth_token` | Twilio auth token |
| `TWILIO_FROM_NUMBER` | `whatsapp:+14155238886` | Sender number (Twilio/Sandbox) |
| `TWILIO_TO_NUMBER` | `whatsapp:+91XXXXXXXXXX` | Recipient number (safety officer) |
| `ALERT_COOLDOWN_SECONDS` | `30` | Min gap between repeated alerts |
| `BASE_SERVER_URL` | `http://localhost:8000` | Public-facing server URL for media |

## 7.3 Quick Start Commands

```bash
# Backend Setup
cd backend
pip install -r requirements.txt
# Place trained model at: backend/models/best.pt
uvicorn main:app --reload --port 8000

# Frontend Setup
cd frontend
npm install
npm run dev

# Open Dashboard
# Visit http://localhost:5173

# Verify WhatsApp Sandbox
cd backend
python -m services.twilio_alerts
```

## 7.4 Key Dependencies & Versions

| Package | Version | Purpose |
|---|---|---|
| fastapi | 0.104.1 | Async web framework |
| uvicorn[standard] | 0.24.0 | ASGI server |
| sqlalchemy | 2.0.23 | Database ORM |
| pydantic | 2.5.2 | Data validation |
| ultralytics | 8.0.235 | YOLOv8 framework |
| opencv-python-headless | 4.8.1.78 | Computer vision |
| numpy | 1.26.2 | Numerical computing |
| pillow | 10.1.0 | Image processing |
| twilio | ≥8.0.0 | SMS/WhatsApp alerts |
| python-dotenv | ≥1.0.0 | Environment variables |
| react | 18.2.0 | UI framework |
| vite | 5.0.8 | Build tool |
| recharts | 2.10.3 | Data visualization |
| axios | 1.6.2 | HTTP client |
| react-router-dom | 6.21.0 | Client-side routing |
| lucide-react | 0.294.0 | Icon library |

## 7.5 Code Metrics Summary

| Metric | Value |
|---|---|
| **Total Backend Python Files** | 18 |
| **Total Frontend JSX/JS Files** | 12 |
| **Total CSS Files** | 6 |
| **Backend Lines of Code** | ~1,950 |
| **Frontend Lines of Code** | ~1,550 |
| **Total Lines of Code** | ~3,500 |
| **Database Tables** | 3 |
| **API Endpoints** | 22 |
| **AI Model Classes** | 17 |
| **Service Modules** | 8 |
| **Pipeline Modules** | 3 |
| **Frontend Pages** | 5 |

---

> **End of Master Project Document**  
> **SafeGuard AI v1.0.0**  
> *Generated by comprehensive autonomous codebase analysis*

---
