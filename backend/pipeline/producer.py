"""
SafeGuard AI - Frame Producer Thread
Dedicated thread for capturing video frames from webcam or RTSP stream.
"""
import cv2
import threading
import queue
import time
from config import MAX_QUEUE_SIZE, FRAME_SIZE


class FrameProducer(threading.Thread):
    """
    Captures frames in a dedicated thread and pushes them to a shared queue.
    If queue is full, oldest frame is dropped to maintain zero-latency.
    """

    def __init__(self, source, frame_queue: queue.Queue):
        super().__init__(daemon=True)
        self.source = source
        self.frame_queue = frame_queue
        self._stop_event = threading.Event()
        self._cap = None

    def run(self):
        """Main capture loop."""
        # Determine if source is webcam index or RTSP URL
        src = int(self.source) if str(self.source).isdigit() else self.source
        self._cap = cv2.VideoCapture(src)
        self._cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)  # Prevent OpenCV from buffering frames

        if not self._cap.isOpened():
            print(f"[Producer] ERROR: Cannot open video source: {self.source}")
            return

        print(f"[Producer] Started capturing from: {self.source}")

        while not self._stop_event.is_set():
            ret, frame = self._cap.read()
            if not ret:
                print("[Producer] Frame capture failed, retrying...")
                time.sleep(0.1)
                continue

            # Resize for model input
            frame = cv2.resize(frame, (FRAME_SIZE, FRAME_SIZE))

            # Drop oldest if queue is full (zero-latency strategy)
            if self.frame_queue.full():
                try:
                    self.frame_queue.get_nowait()
                except queue.Empty:
                    pass

            self.frame_queue.put(frame)

        self._cap.release()
        print("[Producer] Stopped.")

    def stop(self):
        """Signal the thread to stop."""
        self._stop_event.set()

    @property
    def is_running(self):
        return self.is_alive() and not self._stop_event.is_set()
