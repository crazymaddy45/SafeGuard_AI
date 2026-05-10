"""
SafeGuard AI - Stream Pipeline Manager
Orchestrates Producer + Consumer lifecycle as a singleton.
"""
import asyncio
import queue
import threading
import time
import cv2
import numpy as np
from config import MAX_QUEUE_SIZE, OUTPUT_QUEUE_SIZE, CAMERA_SOURCE, STREAM_JPEG_QUALITY
from services.detector import Detector
from pipeline.producer import FrameProducer
from pipeline.consumer import FrameConsumer
from database import SessionLocal
from models import Violation


class StreamManager:
    """
    Singleton that manages the full video processing pipeline.
    Provides start/stop control and access to output frames and metrics.
    """

    _instance = None
    _lock = threading.Lock()

    def __new__(cls):
        with cls._lock:
            if cls._instance is None:
                cls._instance = super().__new__(cls)
                cls._instance._initialized = False
            return cls._instance

    def __init__(self):
        if self._initialized:
            return
        self._initialized = True

        self._detector = Detector()
        self._producer: FrameProducer | None = None
        self._consumer: FrameConsumer | None = None
        self._raw_queue: queue.Queue = queue.Queue(maxsize=MAX_QUEUE_SIZE)
        self._output_queue: queue.Queue = queue.Queue(maxsize=OUTPUT_QUEUE_SIZE)
        self._is_running = False
        self._camera_source = CAMERA_SOURCE
        self._privacy_mode = True
        self._db_writer_thread: threading.Thread | None = None
        self._db_stop_event = threading.Event()

    def start(self, camera_source=None, privacy_mode: bool = True):
        """Start the producer-consumer pipeline."""
        if self._is_running:
            print("[StreamManager] Already running.")
            return

        source = camera_source if camera_source is not None else self._camera_source
        # Convert numeric strings to int for cv2.VideoCapture
        if isinstance(source, str) and source.strip().isdigit():
            source = int(source.strip())
        self._camera_source = source
        self._privacy_mode = privacy_mode

        # Load AI model
        if not self._detector.is_loaded:
            self._detector.load()

        # Clear queues
        self._raw_queue = queue.Queue(maxsize=MAX_QUEUE_SIZE)
        self._output_queue = queue.Queue(maxsize=OUTPUT_QUEUE_SIZE)

        # Start producer
        self._producer = FrameProducer(self._camera_source, self._raw_queue)
        self._producer.start()

        # Start consumer
        self._consumer = FrameConsumer(
            self._raw_queue, self._output_queue,
            self._detector, self._privacy_mode,
        )
        self._consumer.start()

        # Start DB writer
        self._db_stop_event.clear()
        self._db_writer_thread = threading.Thread(target=self._db_writer_loop, daemon=True)
        self._db_writer_thread.start()

        self._is_running = True
        print(f"[StreamManager] Pipeline started (source={self._camera_source}).")

    def stop(self):
        """Stop all pipeline threads and wait for them to finish."""
        if not self._is_running:
            return

        self._is_running = False

        if self._producer:
            self._producer.stop()
        if self._consumer:
            self._consumer.stop()

        self._db_stop_event.set()

        # Join threads with timeout to avoid hanging
        for t in (self._producer, self._consumer, self._db_writer_thread):
            if t and t.is_alive():
                t.join(timeout=3.0)

        print("[StreamManager] Pipeline stopped.")

    def restart(self, camera_source=None, privacy_mode: bool = True):
        """Restart the pipeline (convenience wrapper)."""
        self.stop()
        time.sleep(0.5)  # Brief pause to release camera
        self.start(camera_source=camera_source, privacy_mode=privacy_mode)

    def get_frame(self) -> np.ndarray | None:
        """Get the latest annotated frame (non-blocking)."""
        try:
            return self._output_queue.get_nowait()
        except queue.Empty:
            return None

    async def generate_frames_async(self):
        """
        Async generator yielding MJPEG frames for HTTP streaming.

        Uses asyncio.sleep instead of blocking queue.get so that the FastAPI
        event loop is never blocked — SSE, metrics, and other async endpoints
        continue to work while the video stream is active.
        """
        while self._is_running:
            frame = self.get_frame()  # non-blocking

            if frame is None:
                # No frame available — yield a placeholder and wait briefly
                blank = np.zeros((480, 640, 3), dtype=np.uint8)
                cv2.putText(blank, "Waiting for frames...", (150, 240),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.8, (100, 100, 100), 2)
                _, buffer = cv2.imencode(".jpg", blank)
                yield (
                    b"--frame\r\n"
                    b"Content-Type: image/jpeg\r\n\r\n" + buffer.tobytes() + b"\r\n"
                )
                await asyncio.sleep(0.1)  # non-blocking wait
                continue

            _, buffer = cv2.imencode(
                ".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, STREAM_JPEG_QUALITY]
            )
            yield (
                b"--frame\r\n"
                b"Content-Type: image/jpeg\r\n\r\n" + buffer.tobytes() + b"\r\n"
            )
            # Small yield to let the event loop breathe
            await asyncio.sleep(0.01)

    # Keep the synchronous version as a fallback (not used by the router)
    def generate_frames(self):
        """Synchronous generator — use generate_frames_async for FastAPI."""
        while self._is_running:
            frame = self.get_frame()
            if frame is None:
                blank = np.zeros((480, 640, 3), dtype=np.uint8)
                cv2.putText(blank, "Waiting for frames...", (150, 240),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.8, (100, 100, 100), 2)
                _, buffer = cv2.imencode(".jpg", blank)
                yield (
                    b"--frame\r\n"
                    b"Content-Type: image/jpeg\r\n\r\n" + buffer.tobytes() + b"\r\n"
                )
                time.sleep(0.1)
                continue

            _, buffer = cv2.imencode(
                ".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, STREAM_JPEG_QUALITY]
            )
            yield (
                b"--frame\r\n"
                b"Content-Type: image/jpeg\r\n\r\n" + buffer.tobytes() + b"\r\n"
            )

    def get_metrics(self) -> dict:
        """Get current live metrics from consumer."""
        if self._consumer:
            return self._consumer.get_metrics()
        return {
            "worker_count": 0,
            "safety_score": 100.0,
            "active_violations": 0,
            "helmet_violations": 0,
            "vest_violations": 0,
            "glove_violations": 0,
            "shoe_violations": 0,
            "fall_detected": False,
            "privacy_mode": self._privacy_mode,
            "is_streaming": False,
        }

    def get_compliance_snapshot(self) -> dict:
        """Get current compliance score data."""
        if self._consumer:
            return self._consumer.compliance_calc.get_snapshot()
        return {"score": 100.0, "safe_time": 0, "violation_time": 0, "worker_count": 0}

    def set_privacy_mode(self, enabled: bool):
        """Toggle privacy mode at runtime."""
        self._privacy_mode = enabled
        if self._consumer:
            self._consumer.privacy_mode = enabled

    def reset_compliance(self):
        """Reset the compliance score calculator (e.g., at shift change)."""
        if self._consumer:
            self._consumer.compliance_calc.reset()

    @property
    def is_running(self):
        return self._is_running

    def _db_writer_loop(self):
        """Background thread that writes violations to the database."""
        while not self._db_stop_event.is_set():
            if self._consumer is None:
                time.sleep(1)
                continue

            try:
                violation_data = self._consumer.db_violation_queue.get(timeout=2.0)
            except queue.Empty:
                continue

            db = None
            try:
                db = SessionLocal()
                violation = Violation(
                    type=violation_data["type"],
                    description=violation_data["description"],
                    severity=violation_data.get("severity", "HIGH"),
                    track_id=violation_data.get("track_id"),
                    snapshot_path=violation_data.get("snapshot_path"),
                )
                db.add(violation)
                db.commit()
            except Exception as e:
                print(f"[DBWriter] Error saving violation: {e}")
            finally:
                if db:
                    db.close()
