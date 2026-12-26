from io import BytesIO

from fastapi.testclient import TestClient
from PIL import Image

from server.config import Settings
from server.main import create_app


def fake_assessment(image, models, settings):
    return {
        "cnn": {"damage_score": 0.1, "label": "Intact", "threshold": 0.5},
        "yolo": {"confidence_threshold": 0.25, "count": 0, "detections": []},
        "bounding_box_coverage": 0.0,
        "condition_grade": "Intact",
    }


def image_bytes() -> bytes:
    output = BytesIO()
    Image.new("RGB", (32, 32), color="white").save(output, format="JPEG")
    return output.getvalue()


def test_guest_assessment_is_rate_limited_and_runs_inference(monkeypatch):
    monkeypatch.setattr("server.main.assess_image", fake_assessment)
    settings = Settings(guest_rate_limit_requests=1, guest_rate_limit_window_seconds=60)
    app = create_app(settings=settings, load_on_startup=False)
    app.state.models = object()
    client = TestClient(app)

    first = client.post("/api/assess", files={"file": ("screen.jpg", image_bytes(), "image/jpeg")}, headers={"X-Forwarded-For": "203.0.113.10"})
    second = client.post("/api/assess", files={"file": ("screen.jpg", image_bytes(), "image/jpeg")}, headers={"X-Forwarded-For": "203.0.113.10"})

    assert first.status_code == 200
    assert first.json()["condition_grade"] == "Intact"
    assert second.status_code == 429
    assert second.headers["retry-after"] == "60"


def test_guest_assessment_keeps_cors_restricted():
    settings = Settings(cors_origins=("https://worthit.example",))
    app = create_app(settings=settings, load_on_startup=False)
    client = TestClient(app)

    response = client.options("/api/assess", headers={"Origin": "https://evil.example", "Access-Control-Request-Method": "POST"})

    assert response.status_code == 400
    assert "access-control-allow-origin" not in response.headers
