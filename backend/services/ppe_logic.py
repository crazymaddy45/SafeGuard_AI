"""
SafeGuard AI - PPE Compliance Logic (Absence-Based Detection)

Strategy: For every detected Person, we check whether the required PPE items
(Helmet, Safety Vest) are PRESENT and overlapping with that person.
If the item is NOT detected overlapping the person → violation.

For Helmets specifically, we also cross-check against Head detections
for higher accuracy (a Helmet should overlap the head region).
"""
from config import (
    PERSON_CLASS_ID,
    HEAD_CLASS_ID,
    HELMET_CLASS_ID,
    VEST_CLASS_ID,
    GLOVES_CLASS_ID,
    SHOES_CLASS_ID,
    PPE_CONTAINMENT_THRESHOLD,
    HELMET_HEAD_OVERLAP_THRESHOLD,
)


def _containment(inner_box, outer_box) -> float:
    """
    Calculate what fraction of `inner_box` area is contained within `outer_box`.

    This is better than IoU for PPE matching because PPE items (helmets, vests)
    are much smaller than Person bounding boxes. A small item fully inside a
    large person would have low IoU but high containment.
    """
    x1 = max(inner_box[0], outer_box[0])
    y1 = max(inner_box[1], outer_box[1])
    x2 = min(inner_box[2], outer_box[2])
    y2 = min(inner_box[3], outer_box[3])

    inter_area = max(0, x2 - x1) * max(0, y2 - y1)
    inner_area = (inner_box[2] - inner_box[0]) * (inner_box[3] - inner_box[1])

    return inter_area / inner_area if inner_area > 0 else 0.0


def _iou(box_a, box_b) -> float:
    """Calculate Intersection over Union between two bounding boxes."""
    x1 = max(box_a[0], box_b[0])
    y1 = max(box_a[1], box_b[1])
    x2 = min(box_a[2], box_b[2])
    y2 = min(box_a[3], box_b[3])

    inter_area = max(0, x2 - x1) * max(0, y2 - y1)
    if inter_area == 0:
        return 0.0

    area_a = (box_a[2] - box_a[0]) * (box_a[3] - box_a[1])
    area_b = (box_b[2] - box_b[0]) * (box_b[3] - box_b[1])
    union_area = area_a + area_b - inter_area

    return inter_area / union_area if union_area > 0 else 0.0


def _is_inside_vertically(inner_box, outer_box, top_fraction: float = 1.0) -> bool:
    """
    Check if inner_box center falls within the top `top_fraction` of outer_box.
    Used for spatial sanity checks (e.g., helmet should be in upper part of person).
    """
    inner_cy = (inner_box[1] + inner_box[3]) / 2
    outer_top = outer_box[1]
    outer_bottom = outer_box[3]
    cutoff = outer_top + (outer_bottom - outer_top) * top_fraction
    return inner_cy <= cutoff


class PersonCompliance:
    """Compliance result for a single person."""
    __slots__ = ("track_id", "bbox", "has_helmet", "has_vest", "has_gloves", "has_shoes", "is_safe", "violations")

    def __init__(self, track_id: int, bbox: tuple):
        self.track_id = track_id
        self.bbox = bbox
        self.has_helmet = False
        self.has_vest = False
        self.has_gloves = False
        self.has_shoes = False
        self.is_safe = True
        self.violations = []

    def to_dict(self):
        return {
            "track_id": self.track_id,
            "bbox": self.bbox,
            "has_helmet": self.has_helmet,
            "has_vest": self.has_vest,
            "has_gloves": self.has_gloves,
            "has_shoes": self.has_shoes,
            "is_safe": self.is_safe,
            "violations": self.violations,
        }


def check_ppe_compliance(detections: list) -> list:
    """
    Analyze detections to determine PPE compliance for each person.

    Absence-Based Strategy:
    1. Separate persons, heads, helmets, and vests from detections.
    2. For each person, check if a Helmet overlaps with the person
       (and ideally with the Head detected within that person).
    3. For each person, check if a Safety Vest overlaps with the person.
    4. If NO matching PPE item is found → flag a violation.

    Returns: list of PersonCompliance objects.
    """
    persons = [d for d in detections if d.class_id == PERSON_CLASS_ID]
    heads = [d for d in detections if d.class_id == HEAD_CLASS_ID]
    helmets = [d for d in detections if d.class_id == HELMET_CLASS_ID]
    vests = [d for d in detections if d.class_id == VEST_CLASS_ID]
    gloves = [d for d in detections if d.class_id == GLOVES_CLASS_ID]
    shoes = [d for d in detections if d.class_id == SHOES_CLASS_ID]

    results = []

    for person in persons:
        pc = PersonCompliance(track_id=person.track_id, bbox=person.bbox)

        # ── Check Helmet ──
        # A helmet is "worn by" this person if:
        #   1. The helmet box is significantly contained within the person box, AND
        #   2. The helmet is in the upper portion of the person (spatial sanity), AND
        #   3. (Optional, higher accuracy) The helmet overlaps a Head inside this person.
        helmet_found = False

        # First, find heads belonging to this person
        person_heads = []
        for h in heads:
            if _containment(h.bbox, person.bbox) > PPE_CONTAINMENT_THRESHOLD:
                person_heads.append(h)

        for helmet in helmets:
            # Basic check: helmet must be inside the person bounding box
            containment = _containment(helmet.bbox, person.bbox)
            if containment < PPE_CONTAINMENT_THRESHOLD:
                continue

            # Spatial sanity: helmet should be in the top 40% of the person
            if not _is_inside_vertically(helmet.bbox, person.bbox, 0.40):
                continue

            # Higher accuracy: if we detected a Head for this person,
            # check the helmet also overlaps the head
            if person_heads:
                head_match = any(
                    _iou(helmet.bbox, h.bbox) > HELMET_HEAD_OVERLAP_THRESHOLD
                    for h in person_heads
                )
                if head_match:
                    helmet_found = True
                    break
                # If head detected but helmet doesn't overlap it,
                # it might be someone else's helmet — don't count it
            else:
                # No head detected → fall back to person-level check
                helmet_found = True
                break

        pc.has_helmet = helmet_found
        if not helmet_found:
            pc.violations.append("Missing Hardhat")

        # ── Check Safety Vest ──
        # A vest is "worn by" this person if the vest box is significantly
        # contained within the person box and in the middle portion.
        vest_found = False

        for vest in vests:
            containment = _containment(vest.bbox, person.bbox)
            if containment < PPE_CONTAINMENT_THRESHOLD:
                continue

            # Spatial sanity: vest should be in the middle area (top 20-80% of person)
            vest_cy = (vest.bbox[1] + vest.bbox[3]) / 2
            person_top = person.bbox[1]
            person_height = person.bbox[3] - person.bbox[1]
            relative_pos = (vest_cy - person_top) / person_height if person_height > 0 else 0.5

            if 0.15 <= relative_pos <= 0.85:
                vest_found = True
                break

        pc.has_vest = vest_found
        if not vest_found:
            pc.violations.append("Missing Safety Vest")

        # ── Check Gloves ──
        gloves_found = False
        for glove in gloves:
            if _containment(glove.bbox, person.bbox) >= PPE_CONTAINMENT_THRESHOLD:
                gloves_found = True
                break

        pc.has_gloves = gloves_found
        if not gloves_found:
            pc.violations.append("Missing Gloves")

        # ── Check Shoes ──
        shoes_found = False
        for shoe in shoes:
            if _containment(shoe.bbox, person.bbox) >= PPE_CONTAINMENT_THRESHOLD:
                # Spatial sanity: shoes should be in the lower 40% of the person
                shoe_cy = (shoe.bbox[1] + shoe.bbox[3]) / 2
                person_top = person.bbox[1]
                person_height = person.bbox[3] - person.bbox[1]
                relative_pos = (shoe_cy - person_top) / person_height if person_height > 0 else 0.5
                if relative_pos >= 0.60:
                    shoes_found = True
                    break

        pc.has_shoes = shoes_found
        if not shoes_found:
            pc.violations.append("Missing Shoes")

        # Determine overall safety
        pc.is_safe = len(pc.violations) == 0

        results.append(pc)

    return results
