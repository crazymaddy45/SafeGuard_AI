"""
SafeGuard AI - Fall Detection Heuristic
Uses bounding box aspect ratio analysis to detect fallen workers.
"""
import time
from config import PERSON_CLASS_ID, FALL_ASPECT_RATIO_THRESHOLD, FALL_PERSISTENCE_SECONDS


class FallDetector:
    """
    Detects fallen workers by analyzing Person bounding box aspect ratio.
    A person is "fallen" if width/height > FALL_ASPECT_RATIO_THRESHOLD
    and this persists for > FALL_PERSISTENCE_SECONDS.
    """

    def __init__(self):
        # track_id -> first_detected_timestamp
        self._fall_start_times: dict[int, float] = {}

    def check_falls(self, detections: list) -> list:
        """
        Analyze person detections for fall events.
        Returns list of dicts: {"track_id": int, "bbox": tuple, "fallen": bool, "duration": float}
        """
        persons = [d for d in detections if d.class_id == PERSON_CLASS_ID]
        current_time = time.time()
        active_track_ids = set()
        results = []

        for person in persons:
            tid = person.track_id
            active_track_ids.add(tid)
            x1, y1, x2, y2 = person.bbox
            width = x2 - x1
            height = y2 - y1

            if height == 0:
                continue

            aspect_ratio = width / height

            if aspect_ratio > FALL_ASPECT_RATIO_THRESHOLD:
                # Person might be fallen
                if tid not in self._fall_start_times:
                    self._fall_start_times[tid] = current_time

                duration = current_time - self._fall_start_times[tid]
                is_fallen = duration >= FALL_PERSISTENCE_SECONDS

                results.append({
                    "track_id": tid,
                    "bbox": person.bbox,
                    "fallen": is_fallen,
                    "duration": round(duration, 1),
                })
            else:
                # Person is upright — clear any fall timer
                if tid in self._fall_start_times:
                    del self._fall_start_times[tid]

        # Clean up stale track IDs
        stale = [tid for tid in self._fall_start_times if tid not in active_track_ids]
        for tid in stale:
            del self._fall_start_times[tid]

        return results

    def reset(self):
        """Clear all fall tracking state."""
        self._fall_start_times.clear()
