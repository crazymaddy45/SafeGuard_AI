"""
SafeGuard AI - Frame Consumer Thread
Pulls frames from queue, runs full AI inference pipeline, and produces annotated output.
"""
import cv2
import threading
import queue
import time
import numpy as np
from config import (
    PERSON_CLASS_ID, HELMET_CLASS_ID, VEST_CLASS_ID,
    HEAD_CLASS_ID, FACE_CLASS_ID, CLASS_NAMES,
)
from services.detector import Detector, DetectionResult
from services.ppe_logic import check_ppe_compliance
from services.fall_detector import FallDetector
from services.privacy import blur_faces
from services.compliance_score import ComplianceScoreCalculator
from services.glitch_filter import GlitchFilter
from services.evidence_locker import EvidenceLocker
from services.twilio_alerts import get_alerter


# ── Color scheme ──
COLOR_SAFE = (0, 200, 0)       # Green
COLOR_DANGER = (0, 0, 255)     # Red
COLOR_WARNING = (0, 165, 255)  # Orange
COLOR_INFO = (255, 200, 0)     # Cyan-ish
COLOR_FALL = (0, 0, 255)       # Red
COLOR_PPE = (0, 255, 255)      # Yellow
COLOR_HEAD = (255, 150, 0)     # Blue-ish

# PPE class IDs for annotation drawing
PPE_DRAW_IDS = {HELMET_CLASS_ID, VEST_CLASS_ID}


class FrameConsumer(threading.Thread):
    """
    Consumes raw frames, runs detection + analysis, and outputs annotated frames.
    """

    def __init__(
        self,
        input_queue: queue.Queue,
        output_queue: queue.Queue,
        detector: Detector,
        privacy_mode: bool = True,
    ):
        super().__init__(daemon=True)
        self.input_queue = input_queue
        self.output_queue = output_queue
        self.detector = detector
        self.privacy_mode = privacy_mode
        self._stop_event = threading.Event()

        # Sub-services
        self.fall_detector = FallDetector()
        self.compliance_calc = ComplianceScoreCalculator()
        self.glitch_filter = GlitchFilter()
        self.evidence_locker = EvidenceLocker()
        self.twilio_alerter = get_alerter()  # Twilio alert dispatcher (singleton)

        # Live metrics (thread-safe via lock)
        self._metrics_lock = threading.Lock()
        self._metrics = {
            "worker_count": 0,
            "safety_score": 100.0,
            "active_violations": 0,
            "helmet_violations": 0,
            "vest_violations": 0,
            "glove_violations": 0,
            "shoe_violations": 0,
            "fall_detected": False,
            "privacy_mode": privacy_mode,
            "is_streaming": False,
        }

        # Database queue — violations pushed here for async DB writes
        self.db_violation_queue: queue.Queue = queue.Queue(maxsize=100)

    def run(self):
        """Main processing loop."""
        print("[Consumer] Started processing pipeline.")
        self._update_metric("is_streaming", True)

        while not self._stop_event.is_set():
            try:
                frame = self.input_queue.get(timeout=1.0)
            except queue.Empty:
                continue

            annotated, metrics = self._process_frame(frame)

            # Push annotated frame to output (drop old if full)
            if self.output_queue.full():
                try:
                    self.output_queue.get_nowait()
                except queue.Empty:
                    pass
            self.output_queue.put(annotated)

        self._update_metric("is_streaming", False)
        print("[Consumer] Stopped.")

    def _process_frame(self, frame: np.ndarray):
        """Full inference pipeline on a single frame."""

        # 1. Run YOLO detection + tracking
        detections = self.detector.detect(frame)

        # 2. PPE compliance check
        ppe_results = check_ppe_compliance(detections)

        # 3. Fall detection
        fall_results = self.fall_detector.check_falls(detections)

        # 4. Aggregate violations through glitch filter
        active_track_ids = set()
        helmet_violations = 0
        vest_violations = 0
        glove_violations = 0
        shoe_violations = 0
        confirmed_violations = []

        for pr in ppe_results:
            active_track_ids.add(pr.track_id)
            for v in pr.violations:
                is_confirmed = self.glitch_filter.update(pr.track_id, v, True)
                if is_confirmed:
                    confirmed_violations.append({
                        "track_id": pr.track_id,
                        "type": "PPE",
                        "description": v,
                        "bbox": pr.bbox,
                    })
                    if "Hardhat" in v:
                        helmet_violations += 1
                    elif "Vest" in v:
                        vest_violations += 1
                    elif "Gloves" in v:
                        glove_violations += 1
                    elif "Shoes" in v:
                        shoe_violations += 1

            # Clear violations that are no longer active
            if getattr(pr, "has_helmet", False):
                self.glitch_filter.update(pr.track_id, "Missing Hardhat", False)
            if getattr(pr, "has_vest", False):
                self.glitch_filter.update(pr.track_id, "Missing Safety Vest", False)
            if getattr(pr, "has_gloves", False):
                self.glitch_filter.update(pr.track_id, "Missing Gloves", False)
            if getattr(pr, "has_shoes", False):
                self.glitch_filter.update(pr.track_id, "Missing Shoes", False)

        fall_detected = False
        for fr in fall_results:
            active_track_ids.add(fr["track_id"])
            if fr["fallen"]:
                is_confirmed = self.glitch_filter.update(fr["track_id"], "Fall", True)
                if is_confirmed:
                    fall_detected = True
                    confirmed_violations.append({
                        "track_id": fr["track_id"],
                        "type": "FALL",
                        "description": "Man Down - Worker Fallen",
                        "bbox": fr["bbox"],
                    })
            else:
                self.glitch_filter.update(fr["track_id"], "Fall", False)

        # 5. Cleanup stale tracks
        self.glitch_filter.cleanup_stale(active_track_ids)
        self.evidence_locker.cleanup_stale(active_track_ids)

        # 6. Update compliance score
        has_violations = len(confirmed_violations) > 0
        self.compliance_calc.update(len(ppe_results), has_violations)

        # 7. Capture evidence for sustained violations
        for cv_item in confirmed_violations:
            if self.evidence_locker.can_capture(cv_item["track_id"], cv_item["description"]):
                threading.Thread(
                    target=self._async_capture_and_alert,
                    args=(frame.copy(), cv_item.copy(), "Zone A"),
                    daemon=True
                ).start()

        # 8. Privacy mode — blur faces
        if self.privacy_mode:
            frame = blur_faces(frame, detections)

        # 9. Draw annotations
        frame = self._draw_annotations(frame, detections, ppe_results, fall_results, confirmed_violations)

        # 10. Update live metrics
        with self._metrics_lock:
            self._metrics.update({
                "worker_count": len(ppe_results),
                "safety_score": self.compliance_calc.score,
                "active_violations": len(confirmed_violations),
                "helmet_violations": helmet_violations,
                "vest_violations": vest_violations,
                "glove_violations": glove_violations,
                "shoe_violations": shoe_violations,
                "fall_detected": fall_detected,
                "privacy_mode": self.privacy_mode,
                "is_streaming": True,
            })

        return frame, self._metrics.copy()

    def _async_capture_and_alert(self, frame_copy: np.ndarray, cv_item: dict, zone: str):
        """Heavy disk I/O offloaded from the main video thread."""
        snapshot_path = self.evidence_locker.capture(
            frame_copy, cv_item["track_id"], cv_item["description"], cv_item.get("bbox")
        )
        if snapshot_path:
            # Push to DB queue for async storage
            self.db_violation_queue.put({
                "type": cv_item["type"],
                "description": cv_item["description"],
                "track_id": cv_item["track_id"],
                "snapshot_path": snapshot_path,
                "severity": "CRITICAL" if cv_item["type"] == "FALL" else "HIGH",
            })

            # Fire Twilio alert
            self.twilio_alerter.send_alert(
                event_type=cv_item["type"],
                description=cv_item["description"],
                snapshot_path=snapshot_path,
                zone=zone,
            )

    def _draw_annotations(self, frame, detections, ppe_results, fall_results, confirmed):
        """Draw color-coded bounding boxes and labels on the frame."""

        confirmed_track_ids = {c["track_id"] for c in confirmed}

        # Draw PPE annotations
        for pr in ppe_results:
            x1, y1, x2, y2 = pr.bbox
            if pr.is_safe:
                color = COLOR_SAFE
                label = f"SAFE [ID:{pr.track_id}]"
            else:
                color = COLOR_DANGER
                violations_str = ", ".join(pr.violations)
                label = f"UNSAFE: {violations_str} [ID:{pr.track_id}]"

            cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)

            # Label background
            (tw, th), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 1)
            cv2.rectangle(frame, (x1, y1 - th - 10), (x1 + tw + 4, y1), color, -1)
            cv2.putText(frame, label, (x1 + 2, y1 - 5),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)

        # Draw fall annotations
        for fr in fall_results:
            if fr["fallen"]:
                x1, y1, x2, y2 = fr["bbox"]
                cv2.rectangle(frame, (x1, y1), (x2, y2), COLOR_FALL, 3)
                label = f"MAN DOWN! [{fr['duration']}s]"
                cv2.putText(frame, label, (x1, y1 - 15),
                            cv2.FONT_HERSHEY_DUPLEX, 0.8, COLOR_FALL, 2)

        # Draw PPE items (helmets, vests)
        for det in detections:
            if det.class_id in PPE_DRAW_IDS:
                x1, y1, x2, y2 = det.bbox
                cv2.rectangle(frame, (x1, y1), (x2, y2), COLOR_PPE, 1)
                cv2.putText(frame, det.class_name, (x1, y1 - 5),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.4, COLOR_PPE, 1)

        # Draw HUD overlay
        score = self.compliance_calc.score
        hud_color = COLOR_SAFE if score >= 90 else COLOR_WARNING if score >= 70 else COLOR_DANGER
        cv2.putText(frame, f"Safety Score: {score}%", (10, 30),
                    cv2.FONT_HERSHEY_DUPLEX, 0.8, hud_color, 2)
        cv2.putText(frame, f"Workers: {len(ppe_results)}", (10, 60),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, COLOR_INFO, 1)
        cv2.putText(frame, f"Violations: {len(confirmed)}", (10, 85),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6,
                    COLOR_DANGER if confirmed else COLOR_SAFE, 1)

        return frame

    def get_metrics(self) -> dict:
        """Thread-safe access to current metrics."""
        with self._metrics_lock:
            return self._metrics.copy()

    def _update_metric(self, key: str, value):
        with self._metrics_lock:
            self._metrics[key] = value

    def stop(self):
        self._stop_event.set()

    @property
    def is_running(self):
        return self.is_alive() and not self._stop_event.is_set()
