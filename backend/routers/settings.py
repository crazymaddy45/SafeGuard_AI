"""
SafeGuard AI - Settings Router
Endpoints for system configuration management.
"""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from database import get_db
from models import SystemSettings
from schemas import SettingsOut, SettingsUpdate
from pipeline.stream_manager import StreamManager

router = APIRouter(prefix="/api/settings", tags=["Settings"])


def _get_or_create_settings(db: Session) -> SystemSettings:
    """Get settings from DB, or create defaults if not exists."""
    settings = db.query(SystemSettings).filter(SystemSettings.id == 1).first()
    if not settings:
        settings = SystemSettings(id=1)
        db.add(settings)
        db.commit()
        db.refresh(settings)
    return settings


@router.get("/", response_model=SettingsOut)
def get_settings(db: Session = Depends(get_db)):
    """Get current system settings."""
    settings = _get_or_create_settings(db)
    return settings


@router.put("/", response_model=SettingsOut)
def update_settings(update: SettingsUpdate, db: Session = Depends(get_db)):
    """Update system settings."""
    settings = _get_or_create_settings(db)

    # Apply updates
    if update.privacy_mode is not None:
        settings.privacy_mode = update.privacy_mode
        # Apply immediately to running pipeline
        manager = StreamManager()
        manager.set_privacy_mode(update.privacy_mode)

    if update.confidence_threshold is not None:
        settings.confidence_threshold = update.confidence_threshold

    if update.fall_ratio_threshold is not None:
        settings.fall_ratio_threshold = update.fall_ratio_threshold

    if update.violation_persistence is not None:
        settings.violation_persistence = update.violation_persistence

    if update.camera_source is not None:
        settings.camera_source = update.camera_source

    db.commit()
    db.refresh(settings)
    return settings
