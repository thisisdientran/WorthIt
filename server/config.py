from dataclasses import dataclass
from pathlib import Path
import os


@dataclass(frozen=True)
class Settings:
    model_dir: Path = Path(__file__).parent / "models"
    max_upload_bytes: int = 10 * 1024 * 1024
    max_image_width: int = 4096
    max_image_height: int = 4096
    yolo_confidence: float = 0.25
    cnn_damage_threshold: float = 0.5
    minor_coverage_threshold: float = 0.10
    moderate_coverage_threshold: float = 0.35
    cors_origins: tuple[str, ...] = ("http://localhost:5173", "http://localhost:4173")

    @classmethod
    def from_env(cls) -> "Settings":
        origins = tuple(filter(None, os.getenv("WORTHIT_CORS_ORIGINS", "http://localhost:5173,http://localhost:4173").split(",")))
        return cls(
            model_dir=Path(os.getenv("WORTHIT_MODEL_DIR", str(cls.model_dir))),
            max_upload_bytes=int(os.getenv("WORTHIT_MAX_UPLOAD_BYTES", str(cls.max_upload_bytes))),
            cors_origins=origins,
        )
