"""Load both production checkpoints and run one deterministic smoke inference."""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

from PIL import Image

from server.config import Settings
from server.models_runtime import assess_image, load_models


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model-dir", default="server/models", type=Path)
    args = parser.parse_args()
    settings = Settings(model_dir=args.model_dir)
    started = time.perf_counter()
    models = load_models(settings)
    loaded_seconds = time.perf_counter() - started
    inference_started = time.perf_counter()
    result = assess_image(Image.new("RGB", (224, 224), color=(128, 128, 128)), models, settings)
    inference_seconds = time.perf_counter() - inference_started
    print(json.dumps({"models_loaded": True, "model_load_seconds": round(loaded_seconds, 3), "smoke_inference_seconds": round(inference_seconds, 3), "condition_grade": result["condition_grade"], "yolo_count": result["yolo"]["count"]}, indent=2))


if __name__ == "__main__":
    main()
