"""
SafeGuard AI - Snapshots Router (Evidence Locker)
Endpoints for browsing and serving violation snapshot images.
"""
import os
from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse
from config import SNAPSHOTS_DIR
from schemas import SnapshotOut

router = APIRouter(prefix="/api/snapshots", tags=["Snapshots"])


@router.get("/", response_model=list[SnapshotOut])
def list_snapshots():
    """List all evidence snapshots, newest first."""
    if not os.path.exists(SNAPSHOTS_DIR):
        return []

    from datetime import datetime
    
    # Get files and sort by modification time (newest first)
    all_files = [f for f in os.listdir(SNAPSHOTS_DIR) if f.lower().endswith((".jpg", ".jpeg", ".png"))]
    all_files.sort(key=lambda x: os.path.getmtime(os.path.join(SNAPSHOTS_DIR, x)), reverse=True)

    files = []
    for filename in all_files:
        # Parse violation type from filename: {type}_tid{id}_{timestamp}.jpg
        parts = filename.rsplit("_tid", 1)
        violation_type = parts[0].replace("_", " ").title() if parts else "Unknown"

        # Extract timestamp from filename
        timestamp = ""
        if len(parts) > 1:
            ts_part = parts[1].rsplit(".", 1)[0]  # Remove extension
            tid_and_ts = ts_part.split("_", 1)
            if len(tid_and_ts) > 1:
                raw_ts = tid_and_ts[1]
                try:
                    dt = datetime.strptime(raw_ts, "%Y%m%d_%H%M%S")
                    timestamp = dt.strftime("%Y-%m-%d %H:%M:%S")
                except ValueError:
                    timestamp = raw_ts

        files.append(SnapshotOut(
            filename=filename,
            violation_type=violation_type,
            timestamp=timestamp,
            url=f"/api/snapshots/file/{filename}",
        ))

    return files


@router.get("/file/{filename}")
def get_snapshot_file(filename: str):
    """Serve a snapshot image file."""
    filepath = os.path.join(SNAPSHOTS_DIR, filename)
    if not os.path.exists(filepath):
        raise HTTPException(status_code=404, detail="Snapshot not found")
    return FileResponse(filepath, media_type="image/jpeg")


@router.get("/count")
def get_snapshot_count():
    """Get total number of snapshots."""
    if not os.path.exists(SNAPSHOTS_DIR):
        return {"count": 0}

    count = sum(
        1 for f in os.listdir(SNAPSHOTS_DIR)
        if f.lower().endswith((".jpg", ".jpeg", ".png"))
    )
    return {"count": count}


@router.delete("/{filename}")
def delete_snapshot(filename: str):
    """Delete a snapshot file."""
    filepath = os.path.join(SNAPSHOTS_DIR, filename)
    if not os.path.exists(filepath):
        raise HTTPException(status_code=404, detail="Snapshot not found")

    os.remove(filepath)
    return {"status": "deleted", "filename": filename}
