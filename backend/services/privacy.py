"""
SafeGuard AI - Privacy Mode (Face Blurring)
Applies Gaussian blur to detected face regions for GDPR compliance.

Uses the SH17 'Face' class (ID=2) for precise face blurring.
Falls back to Head region or top-of-Person heuristic when Face is not detected.
"""
import cv2
import numpy as np
from config import BLUR_KERNEL_SIZE, PERSON_CLASS_ID, FACE_CLASS_ID, HEAD_CLASS_ID


def blur_faces(frame: np.ndarray, detections: list) -> np.ndarray:
    """
    Apply Gaussian blur to all detected face/head regions.

    Priority:
    1. If Face (class 2) is detected → blur the Face bounding box (most precise).
    2. Else if Head (class 1) is detected → blur the Head bounding box.
    3. Else for each Person → blur the top 25% of the Person box (fallback).

    Args:
        frame: The BGR image frame.
        detections: List of DetectionResult objects.

    Returns:
        Modified frame with faces blurred.
    """
    h, w = frame.shape[:2]

    # Collect all detected Face regions
    face_boxes = [d.bbox for d in detections if d.class_id == FACE_CLASS_ID]
    head_boxes = [d.bbox for d in detections if d.class_id == HEAD_CLASS_ID]

    # Track which persons have been handled (by track_id)
    blurred_regions = set()

    # Strategy 1: Blur detected Face boxes (highest precision)
    for bbox in face_boxes:
        _apply_blur(frame, bbox, h, w)
        blurred_regions.add(bbox)

    # Strategy 2: Blur detected Head boxes not already covered by Face
    for bbox in head_boxes:
        # Skip if a face box already covers a similar region
        if not any(_overlaps(bbox, fb) for fb in face_boxes):
            _apply_blur(frame, bbox, h, w)
            blurred_regions.add(bbox)

    # Strategy 3: Fallback — for Persons with no Face/Head detected,
    # blur the top 25% of the Person bounding box.
    persons = [d for d in detections if d.class_id == PERSON_CLASS_ID]
    for person in persons:
        px1, py1, px2, py2 = person.bbox
        person_height = py2 - py1
        head_region = (px1, py1, px2, py1 + int(person_height * 0.25))

        # Check if any Face or Head box is already inside this person's head area
        has_face_or_head = any(
            _overlaps(head_region, fb) for fb in face_boxes
        ) or any(
            _overlaps(head_region, hb) for hb in head_boxes
        )

        if not has_face_or_head:
            _apply_blur(frame, head_region, h, w)

    return frame


def _apply_blur(frame: np.ndarray, bbox: tuple, frame_h: int, frame_w: int):
    """Apply Gaussian blur to a specific bounding box region."""
    x1 = max(0, bbox[0])
    y1 = max(0, bbox[1])
    x2 = min(frame_w, bbox[2])
    y2 = min(frame_h, bbox[3])

    if x2 > x1 and y2 > y1:
        roi = frame[y1:y2, x1:x2]
        blurred = cv2.GaussianBlur(roi, (BLUR_KERNEL_SIZE, BLUR_KERNEL_SIZE), 30)
        frame[y1:y2, x1:x2] = blurred


def _overlaps(box_a: tuple, box_b: tuple, threshold: float = 0.3) -> bool:
    """Check if two boxes overlap beyond a threshold (by containment of smaller in larger)."""
    x1 = max(box_a[0], box_b[0])
    y1 = max(box_a[1], box_b[1])
    x2 = min(box_a[2], box_b[2])
    y2 = min(box_a[3], box_b[3])

    inter = max(0, x2 - x1) * max(0, y2 - y1)
    area_a = max(1, (box_a[2] - box_a[0]) * (box_a[3] - box_a[1]))
    area_b = max(1, (box_b[2] - box_b[0]) * (box_b[3] - box_b[1]))

    smaller_area = min(area_a, area_b)
    return (inter / smaller_area) > threshold
