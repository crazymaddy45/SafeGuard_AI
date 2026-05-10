"""
SafeGuard AI - Smart Glitch Filter (Temporal Persistence Logic)
Prevents false alarms by requiring violations to persist for a minimum duration.
"""
import time
from config import VIOLATION_PERSISTENCE_SECONDS


class GlitchFilter:
    """
    Implements temporal persistence logic.
    A violation is only "confirmed" if it persists for > threshold seconds.
    This filters out camera flickers, motion blur, and momentary misdetections.
    """

    def __init__(self, persistence_seconds: float = VIOLATION_PERSISTENCE_SECONDS):
        self.persistence_seconds = persistence_seconds
        # key: (track_id, violation_type) -> first_seen_timestamp
        self._active_violations: dict[tuple, float] = {}

    def update(self, track_id: int, violation_type: str, is_violating: bool) -> bool:
        """
        Report a violation status for a tracked object.

        Args:
            track_id: The ByteTrack assigned ID.
            violation_type: String like "Missing Hardhat", "Missing Safety Vest", "Fall".
            is_violating: True if the violation is currently detected.

        Returns:
            True if the violation is CONFIRMED (persisted long enough).
        """
        key = (track_id, violation_type)
        now = time.time()

        if is_violating:
            if key not in self._active_violations:
                self._active_violations[key] = now
                return False  # not yet confirmed

            elapsed = now - self._active_violations[key]
            return elapsed >= self.persistence_seconds
        else:
            # Violation cleared — remove tracking
            self._active_violations.pop(key, None)
            return False

    def get_confirmed_violations(self) -> list:
        """Return list of all currently confirmed violations."""
        now = time.time()
        confirmed = []
        for (track_id, vtype), start_time in list(self._active_violations.items()):
            if now - start_time >= self.persistence_seconds:
                confirmed.append({
                    "track_id": track_id,
                    "type": vtype,
                    "duration": round(now - start_time, 1),
                })
        return confirmed

    def cleanup_stale(self, active_track_ids: set, max_stale_seconds: float = 10.0):
        """Remove entries for tracks that no longer exist."""
        now = time.time()
        stale_keys = [
            key for key in self._active_violations
            if key[0] not in active_track_ids
            and (now - self._active_violations[key]) > max_stale_seconds
        ]
        for key in stale_keys:
            del self._active_violations[key]

    def reset(self):
        """Clear all tracking state."""
        self._active_violations.clear()
