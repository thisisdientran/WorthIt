from __future__ import annotations

from io import BytesIO
from pathlib import PurePosixPath
from uuid import UUID

from fastapi import HTTPException, UploadFile, status
from PIL import Image, UnidentifiedImageError

from .config import Settings
from .schemas import AssessmentDetailResponse


async def read_assessment_image(file: UploadFile, settings: Settings) -> tuple[Image.Image, bytes, str]:
    if not file.content_type or not file.content_type.startswith("image/"):
        raise HTTPException(status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, detail="Upload a JPEG, PNG, or WebP image.")
    contents = await file.read(settings.max_upload_bytes + 1)
    try:
        if len(contents) > settings.max_upload_bytes:
            raise HTTPException(status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, detail="Image exceeds the 10 MB upload limit.")
        try:
            image = Image.open(BytesIO(contents))
            image.verify()
            image = Image.open(BytesIO(contents)).convert("RGB")
        except (UnidentifiedImageError, OSError):
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="The uploaded file is not a valid image.") from None
        if image.width > settings.max_image_width or image.height > settings.max_image_height:
            raise HTTPException(status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, detail="Image dimensions exceed the 4096×4096 limit.")
        return image, contents, file.content_type
    finally:
        await file.close()


def assessment_storage_path(user_id: UUID, assessment_id: UUID) -> str:
    return str(PurePosixPath("users", str(user_id), "assessments", f"{assessment_id}.jpg"))


def to_assessment_response(assessment, image_url: str | None = None) -> AssessmentDetailResponse:
    return AssessmentDetailResponse(
        id=str(assessment.id),
        image_url=image_url,
        image_width=assessment.image_width,
        image_height=assessment.image_height,
        cnn= {
            "damage_score": float(assessment.cnn_damage_score),
            "label": assessment.cnn_label,
            "threshold": float(assessment.cnn_threshold),
        },
        yolo={
            "confidence_threshold": float(assessment.yolo_confidence_threshold),
            "detections": assessment.bounding_boxes,
            "count": assessment.crack_count,
        },
        bounding_box_coverage=float(assessment.bounding_box_coverage),
        condition_grade=assessment.condition_grade,
        crack_count=assessment.crack_count,
        yolo_model_version=assessment.yolo_model_version,
        cnn_model_version=assessment.cnn_model_version,
        inference_version=assessment.inference_version,
        created_at=assessment.created_at.isoformat(),
        updated_at=assessment.updated_at.isoformat(),
    )
