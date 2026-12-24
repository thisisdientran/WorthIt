from datetime import datetime, timedelta, timezone

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from fastapi.testclient import TestClient

from server.auth import NeonTokenVerifier
from server.config import Settings
from server.main import create_app


def auth_settings() -> Settings:
    return Settings(
        neon_auth_base_url="https://auth.example.neon.tech/neondb/auth",
        neon_auth_jwks_url="https://auth.example.neon.tech/neondb/auth/.well-known/jwks.json",
        neon_auth_audience="worthit",
    )


private_key = Ed25519PrivateKey.generate()


class FakeJWKClient:
    def get_signing_key_from_jwt(self, token: str):
        return type("SigningKey", (), {"key": private_key.public_key()})()


def make_token(*, exp=None, issuer="https://auth.example.neon.tech", audience="worthit") -> str:
    now = datetime.now(timezone.utc)
    return jwt.encode(
        {"sub": "user-123", "email": "user@example.com", "aud": audience, "iat": now, "exp": exp or now + timedelta(minutes=5), "iss": issuer, "role": "authenticated"},
        private_key,
        algorithm="EdDSA",
    )


def verifier() -> NeonTokenVerifier:
    result = NeonTokenVerifier(auth_settings())
    result._jwks_client = FakeJWKClient()
    return result


def test_neon_token_verifier_returns_user_claims():
    user = verifier().verify(make_token())
    assert user.id == "user-123"
    assert user.email == "user@example.com"
    assert user.issuer == "https://auth.example.neon.tech"


def test_neon_token_verifier_rejects_expired_token():
    with pytest.raises(ValueError, match="Invalid or expired"):
        verifier().verify(make_token(exp=datetime.now(timezone.utc) - timedelta(minutes=1)))


def test_neon_token_verifier_rejects_wrong_issuer_and_audience():
    with pytest.raises(ValueError, match="Invalid or expired"):
        verifier().verify(make_token(issuer="https://other.example/"))
    with pytest.raises(ValueError, match="Invalid or expired"):
        verifier().verify(make_token(audience="other"))


def test_auth_me_requires_a_valid_bearer_token():
    app = create_app(settings=auth_settings(), load_on_startup=False, token_verifier=verifier())
    client = TestClient(app)
    assert client.get("/api/auth/me").status_code == 401
    assert client.get("/api/auth/me", headers={"Authorization": "Bearer invalid"}).status_code == 401
    response = client.get("/api/auth/me", headers={"Authorization": f"Bearer {make_token()}"})
    assert response.status_code == 200
    assert response.json() == {"id": "user-123", "email": "user@example.com"}
