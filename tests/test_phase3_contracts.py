from uuid import uuid4

import pytest
from pydantic import ValidationError

from server.assessment_service import assessment_storage_path
from server.config import Settings
from server.schemas import FeedbackCreate
from server.storage import SupabaseStorage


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


class FakeBucket:
    def __init__(self):
        self.calls = []

    def upload(self, path, contents, options):
        self.calls.append(("upload", path, contents, options))

    def remove(self, paths):
        self.calls.append(("remove", paths))

    def create_signed_url(self, path, expires_in):
        self.calls.append(("signed", path, expires_in))
        return {"signedURL": f"https://storage.test/{path}"}


class FakeStorage:
    def __init__(self, bucket):
        self.bucket = bucket

    def from_(self, bucket_name):
        assert bucket_name == "assessment-images"
        return self.bucket


class FakeClient:
    def __init__(self, bucket):
        self.storage = FakeStorage(bucket)


def test_private_storage_adapter_uses_bucket_operations():
    bucket = FakeBucket()
    storage = SupabaseStorage(Settings(), client=FakeClient(bucket))
    storage.upload("users/u/a.jpg", b"jpeg", "image/jpeg")
    storage.delete("users/u/a.jpg")
    assert storage.signed_url("users/u/a.jpg", 60) == "https://storage.test/users/u/a.jpg"
    assert bucket.calls[0][0] == "upload"
    assert bucket.calls[1] == ("remove", ["users/u/a.jpg"])
