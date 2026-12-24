"""Ownership integration test for a real PostgreSQL database.

Run this test with DATABASE_URL set to an isolated development database or Neon
branch. It is intentionally skipped in the normal unit-test run when no database
URL is configured.
"""

import os
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from server.auth import AuthenticatedUser
from server.config import Settings
from server.db.models import Assessment, User
from server.db.session import create_database_engine, create_session_factory
from server.main import create_app
from server.storage import LocalFilesystemStorage


class TokenMapVerifier:
    def __init__(self, users: dict[str, AuthenticatedUser]):
        self.users = users

    def verify(self, token: str) -> AuthenticatedUser:
        return self.users[token]


def test_assessment_is_not_visible_to_another_user():
    database_url = os.getenv("DATABASE_URL")
    if not database_url:
        pytest.skip("DATABASE_URL is required for the PostgreSQL ownership integration test")

    settings = Settings.from_env()
    engine = create_database_engine(database_url)
    session_factory = create_session_factory(engine)
    issuer = "https://auth.example.neon.tech"
    owner_subject = f"owner-{uuid4()}"
    other_subject = f"other-{uuid4()}"
    owner_identity = AuthenticatedUser(owner_subject, "owner@example.com", issuer, {})
    other_identity = AuthenticatedUser(other_subject, "other@example.com", issuer, {})
    verifier = TokenMapVerifier({"owner-token": owner_identity, "other-token": other_identity})
    assessment_id = uuid4()

    with session_factory() as session:
        owner = User(auth_issuer=issuer, auth_subject=owner_subject, email=owner_identity.email)
        session.add(owner)
        session.flush()
        session.add(
            Assessment(
                id=assessment_id,
                user_id=owner.id,
                image_storage_path=None,
                image_mime_type="image/jpeg",
                image_width=100,
                image_height=100,
                cnn_damage_score=0.1,
                cnn_label="Intact",
                cnn_threshold=0.5,
                yolo_confidence_threshold=0.25,
                crack_count=0,
                bounding_box_coverage=0,
                condition_grade="Intact",
                bounding_boxes=[],
                yolo_model_version="test",
                cnn_model_version="test",
                inference_version="test",
            )
        )
        session.commit()
        owner_id = owner.id

    try:
        app = create_app(
            settings=settings,
            load_on_startup=False,
            token_verifier=verifier,
            session_factory=session_factory,
            storage_service=LocalFilesystemStorage(settings),
        )
        client = TestClient(app)
        assert client.get(f"/api/assessments/{assessment_id}", headers={"Authorization": "Bearer owner-token"}).status_code == 200
        assert client.get(f"/api/assessments/{assessment_id}", headers={"Authorization": "Bearer other-token"}).status_code == 404
    finally:
        with session_factory() as session:
            assessment = session.get(Assessment, assessment_id)
            if assessment:
                session.delete(assessment)
            owner = session.get(User, owner_id)
            if owner:
                session.delete(owner)
            session.commit()
        engine.dispose()
