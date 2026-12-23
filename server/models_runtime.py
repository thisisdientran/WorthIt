from dataclasses import dataclass
from pathlib import Path
from typing import Any

from PIL import Image
import numpy as np

from .config import Settings
from .domain import BoundingBox, bounding_box_coverage, grade_condition
from .preprocessing import prepare_cnn_input


@dataclass
class LoadedModels:
    yolo: Any
    cnn: Any


def load_models(settings: Settings) -> LoadedModels:
    """Load both trained artifacts once during application startup."""
    yolo_path = settings.model_dir / "yolo_best.pt"
    cnn_path = settings.model_dir / "cnn_best.keras"
    if not yolo_path.is_file() or not cnn_path.is_file():
        raise FileNotFoundError(f"Expected model files at {yolo_path} and {cnn_path}")

    try:
        from ultralytics import YOLO
        from tensorflow import keras
    except ImportError as exc:
        raise RuntimeError("Install the ML runtime dependencies from requirements.txt") from exc

    return LoadedModels(yolo=YOLO(str(yolo_path)), cnn=keras.models.load_model(cnn_path))


def assess_image(image: Image.Image, models: LoadedModels, settings: Settings) -> dict[str, Any]:
    rgb = image.convert("RGB")
    cnn_input = prepare_cnn_input(rgb)
    raw_score = models.cnn.predict(cnn_input, verbose=0)
    damage_score = float(np.asarray(raw_score).reshape(-1)[0])

    yolo_result = models.yolo.predict(source=np.asarray(rgb), conf=settings.yolo_confidence, verbose=False)[0]
    boxes: list[BoundingBox] = []
    raw_boxes = yolo_result.boxes
    coordinates = raw_boxes.xyxy.cpu().numpy() if raw_boxes is not None else np.empty((0, 4))
    confidences = raw_boxes.conf.cpu().numpy() if raw_boxes is not None else np.empty((0,))
    class_ids = raw_boxes.cls.cpu().numpy().astype(int) if raw_boxes is not None else np.empty((0,), dtype=int)
    names = yolo_result.names or {}
    for coordinates_row, confidence, class_id in zip(coordinates, confidences, class_ids):
        x1, y1, x2, y2 = map(float, coordinates_row)
        boxes.append(BoundingBox(x1, y1, x2, y2, float(confidence), int(class_id), str(names.get(int(class_id), class_id))))

    width, height = rgb.size
    coverage = bounding_box_coverage(boxes, width, height)
    grade = grade_condition(
        damage_score,
        len(boxes),
        coverage,
        cnn_threshold=settings.cnn_damage_threshold,
        minor_threshold=settings.minor_coverage_threshold,
        moderate_threshold=settings.moderate_coverage_threshold,
    )
    return {
        "cnn": {"damage_score": damage_score, "label": "Damaged" if damage_score >= settings.cnn_damage_threshold else "Intact", "threshold": settings.cnn_damage_threshold},
        "yolo": {"confidence_threshold": settings.yolo_confidence, "detections": [box.__dict__ for box in boxes], "count": len(boxes)},
        "bounding_box_coverage": coverage,
        "condition_grade": grade,
    }
