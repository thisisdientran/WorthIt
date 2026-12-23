from pydantic import BaseModel, Field


class BoundingBoxResponse(BaseModel):
    x1: float
    y1: float
    x2: float
    y2: float
    confidence: float = Field(ge=0, le=1)
    class_id: int
    class_name: str


class CNNResponse(BaseModel):
    damage_score: float = Field(ge=0, le=1)
    label: str
    threshold: float


class YOLOResponse(BaseModel):
    confidence_threshold: float
    detections: list[BoundingBoxResponse]
    count: int


class AssessmentResponse(BaseModel):
    cnn: CNNResponse
    yolo: YOLOResponse
    bounding_box_coverage: float = Field(ge=0, le=1, description="Union of detection rectangles / image area; not cracked-pixel coverage")
    condition_grade: str
    experimental: bool = True
    disclaimer: str = "Experimental assessment for informational use only. Bounding-box coverage is not a measurement of cracked pixels."


class HealthResponse(BaseModel):
    status: str
    models_loaded: bool


class AuthUserResponse(BaseModel):
    id: str
    email: str | None = None


class AssessmentDetailResponse(AssessmentResponse):
    id: str
    image_url: str | None = None
    image_width: int
    image_height: int
    crack_count: int
    yolo_model_version: str
    cnn_model_version: str
    inference_version: str
    created_at: str
    updated_at: str


class AssessmentListResponse(BaseModel):
    items: list[AssessmentDetailResponse]
    page: int
    page_size: int
    total: int


class FeedbackCreate(BaseModel):
    rating: int | None = Field(default=None, ge=1, le=5)
    was_accurate: bool | None = None
    comment: str | None = Field(default=None, max_length=2000)


class FeedbackResponse(FeedbackCreate):
    id: str
    assessment_id: str
    created_at: str
    updated_at: str
