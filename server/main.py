from contextlib import asynccontextmanager
from datetime import date, timedelta
from io import BytesIO
import uuid
from uuid import UUID
from typing import AsyncIterator

from fastapi import Depends, FastAPI, File, HTTPException, Query, Request, Response, UploadFile, status
from fastapi.middleware.cors import CORSMiddleware
from PIL import Image, UnidentifiedImageError

from .config import Settings
from .controls import InMemoryRateLimiter, InferenceCapacityError, InferenceController
from .auth import NeonTokenVerifier, current_user_dependency
from .assessment_service import assessment_storage_path, read_assessment_image, to_assessment_response
from .db.models import Assessment, Feedback, User
from .db.session import create_database_engine, create_session_factory
from .models_runtime import LoadedModels, assess_image, load_models
from .schemas import AssessmentDetailResponse, AssessmentListResponse, AssessmentResponse, AuthUserResponse, FeedbackCreate, FeedbackResponse, HealthResponse
from .storage import LocalFilesystemStorage, S3CompatibleStorage, StorageError
from sqlalchemy import func, select


def create_app(*, settings: Settings | None = None, load_on_startup: bool = True, token_verifier: NeonTokenVerifier | None = None, session_factory=None, storage_service=None) -> FastAPI:
    app_settings = settings or Settings.from_env()
    verifier = token_verifier or NeonTokenVerifier(app_settings)
    db_factory = session_factory
    if db_factory is None and app_settings.database_url:
        db_factory = create_session_factory(create_database_engine(app_settings.database_url))
    storage = storage_service
    if storage is None:
        if app_settings.storage_backend == "local":
            storage = LocalFilesystemStorage(app_settings)
        elif app_settings.storage_backend == "s3" and app_settings.s3_bucket and app_settings.s3_endpoint_url:
            storage = S3CompatibleStorage(app_settings)
    guest_limiter = InMemoryRateLimiter(app_settings.guest_rate_limit_requests, app_settings.guest_rate_limit_window_seconds)
    inference_controller = InferenceController(app_settings.max_concurrent_inferences, app_settings.inference_queue_timeout_seconds)

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        if load_on_startup:
            app.state.models = load_models(app_settings)
        yield
        app.state.models = None

    app = FastAPI(title="WorthIt Assessment API", version="0.1.0", lifespan=lifespan)
    app.state.models = None
    app.add_middleware(
        CORSMiddleware,
        allow_origins=list(app_settings.cors_origins),
        allow_credentials=False,
        allow_methods=["GET", "POST", "DELETE"],
        allow_headers=["*"],
    )

    @app.get("/api/health", response_model=HealthResponse)
    async def health() -> HealthResponse:
        loaded = app.state.models is not None
        return HealthResponse(status="ok" if loaded or not load_on_startup else "degraded", models_loaded=loaded)

    @app.get("/api/auth/me", response_model=AuthUserResponse)
    async def auth_me(current_user=Depends(current_user_dependency(verifier))) -> AuthUserResponse:
        return AuthUserResponse(id=current_user.id, email=current_user.email)

    @app.post("/api/assess", response_model=AssessmentResponse)
    async def assess(request: Request, file: UploadFile = File(...)) -> AssessmentResponse:
        forwarded_for = request.headers.get("x-forwarded-for")
        client_key = forwarded_for.split(",", 1)[0].strip() if forwarded_for else (request.client.host if request.client else "unknown")
        rate_limit = guest_limiter.check(client_key or "unknown")
        if not rate_limit.allowed:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Guest assessment rate limit exceeded. Try again later.",
                headers={
                    "Retry-After": str(rate_limit.retry_after_seconds),
                    "X-RateLimit-Limit": str(app_settings.guest_rate_limit_requests),
                    "X-RateLimit-Remaining": "0",
                },
            )
        if not file.content_type or not file.content_type.startswith("image/"):
            raise HTTPException(status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, detail="Upload a JPEG, PNG, or WebP image.")
        contents = await file.read(app_settings.max_upload_bytes + 1)
        if len(contents) > app_settings.max_upload_bytes:
            raise HTTPException(status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, detail="Image exceeds the 10 MB upload limit.")
        try:
            image = Image.open(BytesIO(contents))
            image.verify()
            image = Image.open(BytesIO(contents)).convert("RGB")
        except (UnidentifiedImageError, OSError):
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="The uploaded file is not a valid image.") from None
        finally:
            contents = b""
            await file.close()
        if image.width > app_settings.max_image_width or image.height > app_settings.max_image_height:
            raise HTTPException(status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, detail="Image dimensions exceed the 4096×4096 limit.")
        models: LoadedModels | None = app.state.models
        if models is None:
            raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Assessment models are not loaded.")
        try:
            return AssessmentResponse(**await inference_controller.run(assess_image, image, models, app_settings))
        except InferenceCapacityError:
            raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Assessment capacity is temporarily unavailable.") from None
        except Exception as exc:
            raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Assessment failed while running the models.") from exc

    def require_persistence() -> None:
        if db_factory is None or storage is None:
            raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Persistent assessments are not configured.")

    def find_user(session, current_user):
        return session.scalar(select(User).where(User.auth_issuer == current_user.issuer, User.auth_subject == current_user.id))

    def ensure_user(session, current_user):
        user = find_user(session, current_user)
        if user is None:
            user = User(auth_issuer=current_user.issuer, auth_subject=current_user.id, email=current_user.email)
            session.add(user)
            session.flush()
        elif current_user.email and user.email != current_user.email:
            user.email = current_user.email
        return user

    def signed_url(path: str | None) -> str | None:
        if not path or storage is None:
            return None
        try:
            return storage.signed_url(path, app_settings.image_signed_url_ttl)
        except StorageError as exc:
            raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail="Unable to access the assessment image.") from exc

    @app.get("/api/storage/{storage_path:path}")
    async def get_local_image(storage_path: str, current_user=Depends(current_user_dependency(verifier))) -> Response:
        if not isinstance(storage, LocalFilesystemStorage) or db_factory is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Local image storage is unavailable.")
        with db_factory() as session:
            user = find_user(session, current_user)
            assessment = session.scalar(select(Assessment).where(Assessment.image_storage_path == storage_path, Assessment.user_id == user.id)) if user else None
            if assessment is None:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Image not found.")
            try:
                contents = storage.read(storage_path)
            except StorageError as exc:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Image not found.") from exc
            return Response(content=contents, media_type=assessment.image_mime_type, headers={"Cache-Control": "private, max-age=300"})

    @app.post("/api/assessments", response_model=AssessmentDetailResponse, status_code=status.HTTP_201_CREATED)
    async def create_assessment(file: UploadFile = File(...), current_user=Depends(current_user_dependency(verifier))) -> AssessmentDetailResponse:
        require_persistence()
        image, contents, content_type = await read_assessment_image(file, app_settings)
        models: LoadedModels | None = app.state.models
        if models is None:
            raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Assessment models are not loaded.")
        try:
            result = await inference_controller.run(assess_image, image, models, app_settings)
        except InferenceCapacityError:
            raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Assessment capacity is temporarily unavailable.") from None
        except Exception as exc:
            raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Assessment failed while running the models.") from exc
        assessment_id = uuid.uuid4()
        path = ""
        try:
            with db_factory() as session:
                user = ensure_user(session, current_user)
                path = assessment_storage_path(user.id, assessment_id)
                storage.upload(path, contents, content_type)
                assessment = Assessment(
                    id=assessment_id,
                    user_id=user.id,
                    image_storage_path=path,
                    image_mime_type=content_type,
                    image_width=image.width,
                    image_height=image.height,
                    cnn_damage_score=result["cnn"]["damage_score"],
                    cnn_label=result["cnn"]["label"],
                    cnn_threshold=result["cnn"]["threshold"],
                    yolo_confidence_threshold=result["yolo"]["confidence_threshold"],
                    crack_count=result["yolo"]["count"],
                    bounding_box_coverage=result["bounding_box_coverage"],
                    condition_grade=result["condition_grade"],
                    bounding_boxes=result["yolo"]["detections"],
                    yolo_model_version=app_settings.yolo_model_version,
                    cnn_model_version=app_settings.cnn_model_version,
                    inference_version=app_settings.inference_version,
                )
                session.add(assessment)
                session.commit()
                session.refresh(assessment)
        except HTTPException:
            raise
        except Exception as exc:
            try:
                storage.delete(path)
            except StorageError:
                pass
            raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Unable to save the assessment.") from exc
        finally:
            contents = b""
        return to_assessment_response(assessment, signed_url(path))

    @app.get("/api/assessments", response_model=AssessmentListResponse)
    async def list_assessments(
        page: int = Query(1, ge=1),
        page_size: int = Query(20, ge=1, le=100),
        condition: str | None = Query(None),
        from_date: date | None = Query(None),
        to_date: date | None = Query(None),
        current_user=Depends(current_user_dependency(verifier)),
    ) -> AssessmentListResponse:
        require_persistence()
        with db_factory() as session:
            user = find_user(session, current_user)
            if user is None:
                return AssessmentListResponse(items=[], page=page, page_size=page_size, total=0)
            query = select(Assessment).where(Assessment.user_id == user.id)
            if condition:
                query = query.where(Assessment.condition_grade == condition)
            if from_date:
                query = query.where(Assessment.created_at >= from_date)
            if to_date:
                query = query.where(Assessment.created_at < to_date + timedelta(days=1))
            total = session.scalar(select(func.count()).select_from(query.subquery())) or 0
            items = session.scalars(query.order_by(Assessment.created_at.desc()).offset((page - 1) * page_size).limit(page_size)).all()
            responses = [to_assessment_response(item, signed_url(item.image_storage_path)) for item in items]
        return AssessmentListResponse(items=responses, page=page, page_size=page_size, total=total)

    @app.get("/api/assessments/{assessment_id}", response_model=AssessmentDetailResponse)
    async def get_assessment(assessment_id: UUID, current_user=Depends(current_user_dependency(verifier))) -> AssessmentDetailResponse:
        require_persistence()
        with db_factory() as session:
            user = find_user(session, current_user)
            assessment = session.scalar(select(Assessment).where(Assessment.id == assessment_id, Assessment.user_id == user.id)) if user else None
            if assessment is None:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Assessment not found.")
            return to_assessment_response(assessment, signed_url(assessment.image_storage_path))

    @app.delete("/api/assessments/{assessment_id}", status_code=status.HTTP_204_NO_CONTENT)
    async def delete_assessment(assessment_id: UUID, current_user=Depends(current_user_dependency(verifier))) -> None:
        require_persistence()
        with db_factory() as session:
            user = find_user(session, current_user)
            assessment = session.scalar(select(Assessment).where(Assessment.id == assessment_id, Assessment.user_id == user.id)) if user else None
            if assessment is None:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Assessment not found.")
            if assessment.image_storage_path:
                try:
                    storage.delete(assessment.image_storage_path)
                except StorageError as exc:
                    raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail="Unable to remove the assessment image.") from exc
            session.delete(assessment)
            session.commit()

    @app.post("/api/assessments/{assessment_id}/feedback", response_model=FeedbackResponse, status_code=status.HTTP_201_CREATED)
    async def create_feedback(assessment_id: UUID, payload: FeedbackCreate, current_user=Depends(current_user_dependency(verifier))) -> FeedbackResponse:
        if db_factory is None:
            raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Persistent assessments are not configured.")
        with db_factory() as session:
            user = find_user(session, current_user)
            assessment = session.scalar(select(Assessment).where(Assessment.id == assessment_id, Assessment.user_id == user.id)) if user else None
            if assessment is None:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Assessment not found.")
            if session.scalar(select(Feedback).where(Feedback.assessment_id == assessment_id, Feedback.user_id == user.id)):
                raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Feedback already exists for this assessment.")
            feedback = Feedback(assessment_id=assessment_id, user_id=user.id, **payload.model_dump())
            session.add(feedback)
            session.commit()
            session.refresh(feedback)
            return FeedbackResponse(id=str(feedback.id), assessment_id=str(feedback.assessment_id), created_at=feedback.created_at.isoformat(), updated_at=feedback.updated_at.isoformat(), **payload.model_dump())

    @app.get("/api/assessments/{assessment_id}/feedback", response_model=FeedbackResponse)
    async def get_feedback(assessment_id: UUID, current_user=Depends(current_user_dependency(verifier))) -> FeedbackResponse:
        if db_factory is None:
            raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Persistent assessments are not configured.")
        with db_factory() as session:
            user = find_user(session, current_user)
            feedback = session.scalar(select(Feedback).where(Feedback.assessment_id == assessment_id, Feedback.user_id == user.id)) if user else None
            if feedback is None:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Feedback not found.")
            return FeedbackResponse(id=str(feedback.id), assessment_id=str(feedback.assessment_id), rating=feedback.rating, was_accurate=feedback.was_accurate, comment=feedback.comment, created_at=feedback.created_at.isoformat(), updated_at=feedback.updated_at.isoformat())

    return app


app = create_app()
