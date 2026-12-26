from dataclasses import dataclass
from pathlib import Path
import os


@dataclass(frozen=True)
class Settings:
    model_dir: Path = Path(__file__).parent / "models"
    database_url: str | None = None
    neon_auth_base_url: str | None = None
    neon_auth_jwks_url: str | None = None
    neon_auth_issuer: str | None = None
    neon_auth_audience: str | None = None
    max_upload_bytes: int = 10 * 1024 * 1024
    max_image_width: int = 4096
    max_image_height: int = 4096
    yolo_confidence: float = 0.25
    cnn_damage_threshold: float = 0.5
    minor_coverage_threshold: float = 0.10
    moderate_coverage_threshold: float = 0.35
    cors_origins: tuple[str, ...] = ("http://localhost:5173", "http://localhost:4173")
    storage_backend: str = "local"
    local_storage_dir: Path = Path(__file__).parent / "storage"
    local_storage_public_url: str = "http://localhost:8000"
    image_signed_url_ttl: int = 3600
    s3_bucket: str | None = None
    s3_endpoint_url: str | None = None
    s3_region: str | None = None
    s3_access_key_id: str | None = None
    s3_secret_access_key: str | None = None
    yolo_model_version: str = "yolo_best.pt"
    cnn_model_version: str = "cnn_best.keras"
    inference_version: str = "3.0.0"

    @classmethod
    def from_env(cls) -> "Settings":
        origins = tuple(filter(None, os.getenv("WORTHIT_CORS_ORIGINS", "http://localhost:5173,http://localhost:4173").split(",")))
        return cls(
            model_dir=Path(os.getenv("WORTHIT_MODEL_DIR", str(cls.model_dir))),
            database_url=os.getenv("DATABASE_URL"),
            neon_auth_base_url=os.getenv("NEON_AUTH_BASE_URL"),
            neon_auth_jwks_url=os.getenv("NEON_AUTH_JWKS_URL"),
            neon_auth_issuer=os.getenv("NEON_AUTH_ISSUER"),
            neon_auth_audience=os.getenv("NEON_AUTH_AUDIENCE") or None,
            max_upload_bytes=int(os.getenv("WORTHIT_MAX_UPLOAD_BYTES", str(cls.max_upload_bytes))),
            cors_origins=origins,
            storage_backend=os.getenv("WORTHIT_STORAGE_BACKEND", cls.storage_backend).lower(),
            local_storage_dir=Path(os.getenv("WORTHIT_LOCAL_STORAGE_DIR", str(cls.local_storage_dir))),
            local_storage_public_url=os.getenv("WORTHIT_LOCAL_STORAGE_PUBLIC_URL", cls.local_storage_public_url).rstrip("/"),
            image_signed_url_ttl=int(os.getenv("WORTHIT_IMAGE_SIGNED_URL_TTL", str(cls.image_signed_url_ttl))),
            s3_bucket=os.getenv("WORTHIT_S3_BUCKET"),
            s3_endpoint_url=os.getenv("WORTHIT_S3_ENDPOINT_URL") or os.getenv("AWS_ENDPOINT_URL_S3"),
            s3_region=os.getenv("WORTHIT_S3_REGION") or os.getenv("AWS_REGION"),
            s3_access_key_id=os.getenv("WORTHIT_S3_ACCESS_KEY_ID") or os.getenv("AWS_ACCESS_KEY_ID"),
            s3_secret_access_key=os.getenv("WORTHIT_S3_SECRET_ACCESS_KEY") or os.getenv("AWS_SECRET_ACCESS_KEY"),
            yolo_model_version=os.getenv("WORTHIT_YOLO_MODEL_VERSION", cls.yolo_model_version),
            cnn_model_version=os.getenv("WORTHIT_CNN_MODEL_VERSION", cls.cnn_model_version),
            inference_version=os.getenv("WORTHIT_INFERENCE_VERSION", cls.inference_version),
        )
