from dataclasses import dataclass
from typing import Literal

import numpy as np


ConditionGrade = Literal["Intact", "Minor", "Moderate", "Severe", "Uncertain"]


@dataclass(frozen=True)
class BoundingBox:
    x1: float
    y1: float
    x2: float
    y2: float
    confidence: float
    class_id: int
    class_name: str


def grade_condition(
    damage_score: float,
    num_cracks: int,
    coverage: float,
    *,
    cnn_threshold: float = 0.5,
    minor_threshold: float = 0.10,
    moderate_threshold: float = 0.35,
) -> ConditionGrade:
    """Preserve the rule-based grading algorithm from the Colab demo."""
    if damage_score < cnn_threshold and num_cracks == 0:
        return "Intact"
    if damage_score < cnn_threshold or num_cracks == 0:
        return "Uncertain"
    if coverage < minor_threshold:
        return "Minor"
    if coverage < moderate_threshold:
        return "Moderate"
    return "Severe"


def bounding_box_coverage(boxes: list[BoundingBox], width: int, height: int) -> float:
    """Return the union of detection rectangles / image area.

    This is bounding-box coverage, not a measurement of cracked pixels.
    """
    if not boxes or width <= 0 or height <= 0:
        return 0.0
    mask = np.zeros((height, width), dtype=bool)
    for box in boxes:
        x1 = max(0, min(width, int(box.x1)))
        y1 = max(0, min(height, int(box.y1)))
        x2 = max(0, min(width, int(box.x2)))
        y2 = max(0, min(height, int(box.y2)))
        if x2 > x1 and y2 > y1:
            mask[y1:y2, x1:x2] = True
    return float(mask.mean())
