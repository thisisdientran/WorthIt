from datetime import datetime, timedelta, timezone

import jwt
from fastapi.testclient import TestClient

from server.auth import SupabaseTokenVerifier
from server.config import Settings
from server.main import create_app


def auth_settings() -> Settings:
    return Settings(supabase_url="https://example.supabase.co", supabase_jwt_secret="test-secret-with-at-least-32-bytes")


def make_token() -> str:
    now = datetime.now(timezone.utc)
    return jwt.encode(
        {"sub": "user-123", "email": "user@example.com", "aud": "authenticated", "iat": now, "exp": now + timedelta(minutes=5), "iss": "https://example.supabase.co/auth/v1"},
        "test-secret-with-at-least-32-bytes",
        algorithm="HS256",
    )


def test_supabase_token_verifier_returns_user_claims():
    user = SupabaseTokenVerifier(auth_settings()).verify(make_token())
    assert user.id == "user-123"
    assert user.email == "user@example.com"


def test_auth_me_requires_a_valid_bearer_token():
    app = create_app(settings=auth_settings(), load_on_startup=False)
    client = TestClient(app)
    assert client.get("/api/auth/me").status_code == 401
    assert client.get("/api/auth/me", headers={"Authorization": "Bearer invalid"}).status_code == 401
    response = client.get("/api/auth/me", headers={"Authorization": f"Bearer {make_token()}"})
    assert response.status_code == 200
    assert response.json() == {"id": "user-123", "email": "user@example.com"}
