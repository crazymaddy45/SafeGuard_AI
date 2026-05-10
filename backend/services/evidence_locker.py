"""
SafeGuard AI - Automated Evidence Locker
Captures and stores annotated snapshots when sustained violations are detected.
"""
import os
import time
import cv2
import numpy as np
from datetime import datetime
from config import SNAPSHOTS_DIR, SNAPSHOT_COOLDOWN_SECONDS


class EvidenceLocker:
    """
    Automatically captures high-resolution snapshots with annotations
    when a sustained violation is confirmed by the glitch filter.
    """

    def __init__(self):
        import threading
        # (track_id, violation_type) -> last_capture_timestamp
        self._last_capture: dict[tuple, float] = {}
        self._lock = threading.Lock()
        os.makedirs(SNAPSHOTS_DIR, exist_ok=True)

    def can_capture(self, track_id: int, violation_type: str) -> bool:
        """Check if enough time has passed since last capture for this violation (thread-safe)."""
        key = (track_id, violation_type)
        now = time.time()
        with self._lock:
            last = self._last_capture.get(key, 0)
            return (now - last) >= SNAPSHOT_COOLDOWN_SECONDS

    def should_capture(self, track_id: int, violation_type: str) -> bool:
        """Alias for compatibility."""
        return self.can_capture(track_id, violation_type)

    def capture(
        self,
        frame: np.ndarray,
        track_id: int,
        violation_type: str,
        bbox: tuple = None,
    ) -> str | None:
        """
        Save an annotated snapshot of the violation.

        Args:
            frame: Current video frame (BGR).
            track_id: The tracked person ID.
            violation_type: Description of the violation.
            bbox: Optional bounding box (x1, y1, x2, y2) to annotate.

        Returns:
            File path of saved snapshot, or None on failure.
        """
        key = (track_id, violation_type)
        now = time.time()

        if not self.should_capture(track_id, violation_type):
            return None

        with self._lock:
            self._last_capture[key] = now

        # Create annotated copy
        annotated = frame.copy()

        # Draw bounding box if provided
        if bbox:
            x1, y1, x2, y2 = bbox
            cv2.rectangle(annotated, (x1, y1), (x2, y2), (0, 0, 255), 3)
            label = f"VIOLATION: {violation_type} [ID:{track_id}]"
            cv2.putText(
                annotated, label, (x1, y1 - 10),
                cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2,
            )



        # Save file
        safe_vtype = violation_type.replace(" ", "_").lower()
        filename = f"{safe_vtype}_tid{track_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.jpg"
        filepath = os.path.join(SNAPSHOTS_DIR, filename)

        try:
            cv2.imwrite(filepath, annotated, [cv2.IMWRITE_JPEG_QUALITY, 95])
            return filepath
        except Exception as e:
            print(f"[EvidenceLocker] Failed to save snapshot: {e}")
            return None

    def cleanup_stale(self, active_track_ids: set, max_stale_seconds: float = 60.0):
        """Remove capture cooldown entries for stale tracks."""
        now = time.time()
        with self._lock:
            stale_keys = [
                key for key in self._last_capture
                if key[0] not in active_track_ids
                and (now - self._last_capture[key]) > max_stale_seconds
            ]
            for key in stale_keys:
                del self._last_capture[key]
