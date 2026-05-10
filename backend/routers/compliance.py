"""
SafeGuard AI - Compliance Router
Endpoints for compliance score data.
"""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from sqlalchemy import desc
from database import get_db
from models import ComplianceLog
from schemas import ComplianceOut, ComplianceCurrent
from pipeline.stream_manager import StreamManager

router = APIRouter(prefix="/api/compliance", tags=["Compliance"])


@router.get("/current", response_model=ComplianceCurrent)
def get_current_compliance():
    """Get the live compliance score from the running pipeline."""
    manager = StreamManager()
    snapshot = manager.get_compliance_snapshot()
    metrics = manager.get_metrics()

    return ComplianceCurrent(
        score=snapshot["score"],
        safe_time=snapshot["safe_time"],
        violation_time=snapshot["violation_time"],
        worker_count=snapshot["worker_count"],
        active_violations=metrics.get("active_violations", 0),
    )


@router.get("/history", response_model=list[ComplianceOut])
def get_compliance_history(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    db: Session = Depends(get_db),
):
    """Get historical compliance log entries."""
    logs = (
        db.query(ComplianceLog)
        .order_by(desc(ComplianceLog.created_at))
        .offset(skip)
        .limit(limit)
        .all()
    )
    return logs


@router.post("/snapshot")
def save_compliance_snapshot(db: Session = Depends(get_db)):
    """Manually save the current compliance state to the database."""
    manager = StreamManager()
    snapshot = manager.get_compliance_snapshot()

    log = ComplianceLog(
        score=snapshot["score"],
        safe_time=snapshot["safe_time"],
        violation_time=snapshot["violation_time"],
        worker_count=snapshot["worker_count"],
    )
    db.add(log)
    db.commit()
    db.refresh(log)

    return {"status": "saved", "id": log.id, "score": log.score}


@router.post("/reset")
def reset_compliance():
    """Reset the compliance score (e.g., at shift change)."""
    manager = StreamManager()
    manager.reset_compliance()
    return {"status": "reset", "score": 100.0}
