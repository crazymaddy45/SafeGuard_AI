"""
SafeGuard AI - FastAPI Application Entry Point
"""
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from database import create_tables
from routers import stream, violations, compliance, snapshots, settings


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifecycle: startup & shutdown."""
    # ── Startup ──
    print("=" * 60)
    print("  SafeGuard AI - Industrial HSE Monitor")
    print("  Starting up...")
    print("=" * 60)

    create_tables()
    print("[Startup] Database tables created.")

    # Initialize default settings
    from database import SessionLocal
    from models import SystemSettings
    db = SessionLocal()
    existing = db.query(SystemSettings).filter(SystemSettings.id == 1).first()
    if not existing:
        db.add(SystemSettings(id=1))
        db.commit()
        print("[Startup] Default settings initialized.")
    db.close()

    yield

    # ── Shutdown ──
    print("[Shutdown] Stopping stream pipeline...")
    from pipeline.stream_manager import StreamManager
    manager = StreamManager()
    manager.stop()
    print("[Shutdown] SafeGuard AI stopped.")


app = FastAPI(
    title="SafeGuard AI",
    description="Integrated Industrial Health, Safety & Environment Monitor",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS — allow React frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount routers
app.include_router(stream.router)
app.include_router(violations.router)
app.include_router(compliance.router)
app.include_router(snapshots.router)
app.include_router(settings.router)


@app.get("/")
def root():
    return {
        "name": "SafeGuard AI",
        "version": "1.0.0",
        "status": "running",
        "docs": "/docs",
    }


@app.get("/api/health")
def health_check():
    from pipeline.stream_manager import StreamManager
    manager = StreamManager()
    return {
        "status": "healthy",
        "stream_running": manager.is_running,
        "metrics": manager.get_metrics(),
    }
