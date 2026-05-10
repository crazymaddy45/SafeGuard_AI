"""
SafeGuard AI - Violations Router
CRUD endpoints for violation records.
"""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from sqlalchemy import desc
from typing import Optional
from database import get_db
from models import Violation
from schemas import ViolationOut

router = APIRouter(prefix="/api/violations", tags=["Violations"])


@router.get("/", response_model=list[ViolationOut])
def get_violations(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    type_filter: Optional[str] = Query(None, alias="type"),
    db: Session = Depends(get_db),
):
    """Get paginated list of violations, newest first."""
    query = db.query(Violation)

    if type_filter:
        query = query.filter(Violation.type == type_filter.upper())

    violations = query.order_by(desc(Violation.created_at)).offset(skip).limit(limit).all()
    return violations


@router.get("/count")
def get_violation_count(
    type_filter: Optional[str] = Query(None, alias="type"),
    db: Session = Depends(get_db),
):
    """Get total count of violations."""
    query = db.query(Violation)
    if type_filter:
        query = query.filter(Violation.type == type_filter.upper())
    return {"count": query.count()}


@router.get("/recent", response_model=list[ViolationOut])
def get_recent_violations(
    limit: int = Query(10, ge=1, le=50),
    db: Session = Depends(get_db),
):
    """Get most recent violations."""
    violations = (
        db.query(Violation)
        .order_by(desc(Violation.created_at))
        .limit(limit)
        .all()
    )
    return violations


@router.get("/{violation_id}", response_model=ViolationOut)
def get_violation(violation_id: int, db: Session = Depends(get_db)):
    """Get a single violation by ID."""
    violation = db.query(Violation).filter(Violation.id == violation_id).first()
    if not violation:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="Violation not found")
    return violation


@router.delete("/{violation_id}")
def delete_violation(violation_id: int, db: Session = Depends(get_db)):
    """Delete a violation record."""
    violation = db.query(Violation).filter(Violation.id == violation_id).first()
    if not violation:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="Violation not found")
    db.delete(violation)
    db.commit()
    return {"status": "deleted", "id": violation_id}
