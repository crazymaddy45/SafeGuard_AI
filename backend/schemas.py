"""
SafeGuard AI - Pydantic Schemas for API Request/Response
"""
from pydantic import BaseModel
from typing import Optional
from datetime import datetime


# ──────────────────────────── Violation ──────────────────────────────

class ViolationOut(BaseModel):
    id: int
    type: str
    description: str
    severity: str
    track_id: Optional[int] = None
    snapshot_path: Optional[str] = None
    resolved: bool
    created_at: datetime

    class Config:
        from_attributes = True


# ──────────────────────────── Compliance ─────────────────────────────

class ComplianceOut(BaseModel):
    id: int
    score: float
    safe_time: float
    violation_time: float
    worker_count: int
    created_at: datetime

    class Config:
        from_attributes = True


class ComplianceCurrent(BaseModel):
    score: float
    safe_time: float
    violation_time: float
    worker_count: int
    active_violations: int


# ──────────────────────────── Settings ───────────────────────────────

class SettingsOut(BaseModel):
    privacy_mode: bool
    confidence_threshold: float
    fall_ratio_threshold: float
    violation_persistence: float
    camera_source: str

    class Config:
        from_attributes = True


class SettingsUpdate(BaseModel):
    privacy_mode: Optional[bool] = None
    confidence_threshold: Optional[float] = None
    fall_ratio_threshold: Optional[float] = None
    violation_persistence: Optional[float] = None
    camera_source: Optional[str] = None


# ──────────────────────────── Metrics (SSE) ──────────────────────────

class LiveMetrics(BaseModel):
    worker_count: int
    safety_score: float
    active_violations: int
    helmet_violations: int
    vest_violations: int
    glove_violations: int
    shoe_violations: int
    fall_detected: bool
    privacy_mode: bool
    is_streaming: bool


# ──────────────────────────── Snapshot ────────────────────────────────

class SnapshotOut(BaseModel):
    filename: str
    violation_type: str
    timestamp: str
    url: str