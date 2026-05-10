"""
SafeGuard AI - SQLAlchemy ORM Models
"""
from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime, Text
from sqlalchemy.sql import func
from database import Base


class Violation(Base):
    """Records each sustained safety violation detected by the system."""
    __tablename__ = "violations"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    type = Column(String(50), nullable=False)          # 'PPE' | 'FALL'
    description = Column(Text, nullable=False)          # e.g. "Missing Hardhat"
    severity = Column(String(20), default="HIGH")       # LOW | MEDIUM | HIGH | CRITICAL
    track_id = Column(Integer, nullable=True)           # ByteTrack ID
    snapshot_path = Column(String(500), nullable=True)  # Path to evidence image
    resolved = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class ComplianceLog(Base):
    """Periodic snapshots of the zone compliance score."""
    __tablename__ = "compliance_logs"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    score = Column(Float, nullable=False)               # 0-100 percentage
    safe_time = Column(Float, nullable=False)            # Cumulative seconds
    violation_time = Column(Float, nullable=False)       # Cumulative seconds
    worker_count = Column(Integer, default=0)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class SystemSettings(Base):
    """Persisted system configuration – single row table."""
    __tablename__ = "system_settings"

    id = Column(Integer, primary_key=True, default=1)
    privacy_mode = Column(Boolean, default=True)
    confidence_threshold = Column(Float, default=0.5)
    fall_ratio_threshold = Column(Float, default=1.2)
    violation_persistence = Column(Float, default=3.0)
    camera_source = Column(String(200), default="0")     # '0' for webcam
