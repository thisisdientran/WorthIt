from uuid import uuid4

import pytest
from pydantic import ValidationError

from server.assessment_service import assessment_storage_path
from server.config import Settings
from server.schemas import FeedbackCreate
from server.storage import S3CompatibleStorage, StorageError


def test_assessment_storage_path_is_user_scoped():
    user_id = uuid4()
    assessment_id = uuid4()
    assert assessment_storage_path(user_id, assessment_id) == f"users/{user_id}/assessments/{assessment_id}.jpg"


def test_feedback_validates_rating_range_and_comment_length():
    feedback = FeedbackCreate(rating=5, was_accurate=True, comment="Useful result")
    assert feedback.rating == 5

    with pytest.raises(ValidationError):
        FeedbackCreate(rating=6)
    with pytest.raises(ValidationError):
        FeedbackCreate(comment="x" * 2001)


class FakeS3Client:
    def __init__(self):
        self.calls = []

    def put_object(self, **kwargs):
        self.calls.append(("put_object", kwargs))

    def delete_object(self, **kwargs):
        self.calls.append(("delete_object", kwargs))

    def generate_presigned_url(self, operation, Params, ExpiresIn):
        self.calls.append(("signed", operation, Params, ExpiresIn))
        return f"https://storage.test/{Params['Key']}"

    def get_object(self, **kwargs):
        self.calls.append(("get_object", kwargs))

        class Body:
            @staticmethod
            def read():
                return b"jpeg"

        return {"Body": Body()}

def test_private_storage_adapter_uses_bucket_operations():
    client = FakeS3Client()
    settings = Settings(s3_bucket="assessment-images", s3_endpoint_url="https://s3.test")
    storage = S3CompatibleStorage(settings, client=client)
    storage.upload("users/u/a.jpg", b"jpeg", "image/jpeg")
    assert storage.read("users/u/a.jpg") == b"jpeg"
    storage.delete("users/u/a.jpg")
    assert storage.signed_url("users/u/a.jpg", 60) == "https://storage.test/users/u/a.jpg"
    assert client.calls[0][0] == "put_object"
    assert client.calls[0][1]["ContentType"] == "image/jpeg"
    assert client.calls[1][0] == "get_object"
    assert client.calls[2][0] == "delete_object"


def test_s3_storage_rejects_invalid_keys():
    storage = S3CompatibleStorage(Settings(s3_bucket="assessment-images", s3_endpoint_url="https://s3.test"), client=FakeS3Client())
    with pytest.raises(StorageError, match="Invalid storage path"):
        storage.upload("../outside.jpg", b"nope", "image/jpeg")

    with pytest.raises(StorageError, match="Invalid storage path"):
        storage.signed_url("/absolute.jpg", 60)


def test_s3_configuration_accepts_neon_aws_environment(monkeypatch):
    monkeypatch.setenv("WORTHIT_STORAGE_BACKEND", "s3")
    monkeypatch.setenv("WORTHIT_S3_BUCKET", "assessment-images")
    monkeypatch.setenv("AWS_ENDPOINT_URL_S3", "https://storage.test")
    monkeypatch.setenv("AWS_REGION", "us-east-2")
    monkeypatch.setenv("AWS_ACCESS_KEY_ID", "access-key")
    monkeypatch.setenv("AWS_SECRET_ACCESS_KEY", "secret-key")

    settings = Settings.from_env()

    assert settings.storage_backend == "s3"
    assert settings.s3_bucket == "assessment-images"
    assert settings.s3_endpoint_url == "https://storage.test"
    assert settings.s3_region == "us-east-2"
    assert settings.s3_access_key_id == "access-key"
    assert settings.s3_secret_access_key == "secret-key"
