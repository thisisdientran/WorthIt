from contextlib import asynccontextmanager
from io import BytesIO
from typing import AsyncIterator

from fastapi import FastAPI, File, HTTPException, UploadFile, status
from fastapi.middleware.cors import CORSMiddleware
from PIL import Image, UnidentifiedImageError

from .config import Settings
from .models_runtime import LoadedModels, assess_image, load_models
from .schemas import AssessmentResponse, HealthResponse


def create_app(*, settings: Settings | None = None, load_on_startup: bool = True) -> FastAPI:
    app_settings = settings or Settings.from_env()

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
        allow_methods=["GET", "POST"],
        allow_headers=["*"],
    )

    @app.get("/api/health", response_model=HealthResponse)
    async def health() -> HealthResponse:
        loaded = app.state.models is not None
        return HealthResponse(status="ok" if loaded or not load_on_startup else "degraded", models_loaded=loaded)

    @app.post("/api/assess", response_model=AssessmentResponse)
    async def assess(file: UploadFile = File(...)) -> AssessmentResponse:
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
            return AssessmentResponse(**assess_image(image, models, app_settings))
        except Exception as exc:
            raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Assessment failed while running the models.") from exc

    return app


app = create_app()
