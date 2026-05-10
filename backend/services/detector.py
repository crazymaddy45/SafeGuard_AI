"""
SafeGuard AI - YOLOv8 Detection Service
Loads the custom-trained model and runs inference with ByteTrack tracking.
"""
import numpy as np
from ultralytics import YOLO
from config import MODEL_PATH, CONFIDENCE_THRESHOLD, IOU_THRESHOLD, CLASS_NAMES


class DetectionResult:
    """Represents a single detected object."""
    __slots__ = ("class_id", "class_name", "confidence", "bbox", "track_id")

    def __init__(self, class_id: int, confidence: float, bbox: tuple, track_id: int = -1):
        self.class_id = class_id
        self.class_name = CLASS_NAMES.get(class_id, f"class_{class_id}")
        self.confidence = confidence
        self.bbox = bbox          # (x1, y1, x2, y2)
        self.track_id = track_id

    def to_dict(self):
        return {
            "class_id": self.class_id,
            "class_name": self.class_name,
            "confidence": round(self.confidence, 3),
            "bbox": self.bbox,
            "track_id": self.track_id,
        }


class Detector:
    """Wraps YOLOv8 model for inference + ByteTrack tracking."""

    def __init__(self, model_path: str = MODEL_PATH):
        self.model = None
        self.model_path = model_path
        self._loaded = False

    def load(self):
        """Load YOLO model (called once at startup)."""
        try:
            self.model = YOLO(self.model_path)
            self._loaded = True
            print(f"[Detector] Model loaded from {self.model_path}")
        except Exception as e:
            print(f"[Detector] WARNING: Could not load model: {e}")
            self._loaded = False

    @property
    def is_loaded(self):
        return self._loaded

    def detect(self, frame: np.ndarray, conf: float = None, iou: float = None) -> list:
        """
        Run detection + tracking on a single frame.
        Returns list of DetectionResult objects.
        """
        if not self._loaded:
            return []

        conf = conf or CONFIDENCE_THRESHOLD
        iou = iou or IOU_THRESHOLD

        results = self.model.track(
            frame,
            persist=True,
            conf=conf,
            iou=iou,
            tracker="bytetrack.yaml",
            verbose=False,
        )

        detections = []
        if results and len(results) > 0:
            result = results[0]
            boxes = result.boxes

            if boxes is not None and len(boxes) > 0:
                for box in boxes:
                    class_id = int(box.cls[0])
                    confidence = float(box.conf[0])
                    x1, y1, x2, y2 = box.xyxy[0].tolist()
                    bbox = (int(x1), int(y1), int(x2), int(y2))

                    track_id = -1
                    if box.id is not None:
                        track_id = int(box.id[0])

                    detections.append(DetectionResult(
                        class_id=class_id,
                        confidence=confidence,
                        bbox=bbox,
                        track_id=track_id,
                    ))

        return detections
