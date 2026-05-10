"""
SafeGuard AI - Zone-Based Shift Compliance Score Calculator
Provides a mathematically stable safety percentage for the entire camera zone.
"""
import time
import threading


class ComplianceScoreCalculator:
    """
    Calculates Zone-Based Shift Compliance Score.

    Score = (safe_time / (safe_time + violation_time)) * 100

    Updated every frame:
    - If all detected persons are safe → safe_time += delta_t
    - If any violation exists → violation_time += delta_t
    """

    def __init__(self):
        self._safe_time: float = 0.0
        self._violation_time: float = 0.0
        self._last_update: float = time.time()
        self._worker_count: int = 0
        self._lock = threading.Lock()

    def update(self, worker_count: int, has_violations: bool):
        """
        Call on every processed frame to update cumulative times.

        Args:
            worker_count: Number of persons currently detected.
            has_violations: Whether any PPE/Fall violation is active.
        """
        now = time.time()
        with self._lock:
            delta = now - self._last_update
            self._last_update = now
            self._worker_count = worker_count

            # Only count time if there are workers in the zone
            if worker_count > 0:
                if has_violations:
                    self._violation_time += delta
                else:
                    self._safe_time += delta

    @property
    def score(self) -> float:
        """Current compliance percentage (0-100)."""
        with self._lock:
            total = self._safe_time + self._violation_time
            if total == 0:
                return 100.0
            return round((self._safe_time / total) * 100, 1)

    @property
    def safe_time(self) -> float:
        with self._lock:
            return round(self._safe_time, 1)

    @property
    def violation_time(self) -> float:
        with self._lock:
            return round(self._violation_time, 1)

    @property
    def worker_count(self) -> int:
        with self._lock:
            return self._worker_count

    def get_snapshot(self) -> dict:
        """Get current state as a dictionary."""
        with self._lock:
            total = self._safe_time + self._violation_time
            score = round((self._safe_time / total) * 100, 1) if total > 0 else 100.0
            return {
                "score": score,
                "safe_time": round(self._safe_time, 1),
                "violation_time": round(self._violation_time, 1),
                "worker_count": self._worker_count,
            }

    def reset(self):
        """Reset all counters (e.g. at shift change)."""
        with self._lock:
            self._safe_time = 0.0
            self._violation_time = 0.0
            self._last_update = time.time()
            self._worker_count = 0
