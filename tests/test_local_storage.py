from server.config import Settings
from server.storage import LocalFilesystemStorage, StorageError
import pytest


def test_local_storage_upload_read_signed_url_and_delete(tmp_path):
    storage = LocalFilesystemStorage(Settings(local_storage_dir=tmp_path, local_storage_public_url="http://localhost:8000"))
    path = "users/local/assessments/test.jpg"

    storage.upload(path, b"image-bytes", "image/jpeg")
    assert storage.read(path) == b"image-bytes"
    assert storage.signed_url(path, 300) == "http://localhost:8000/api/storage/users%2Flocal%2Fassessments%2Ftest.jpg"

    storage.delete(path)
    assert not (tmp_path / "users/local/assessments/test.jpg").exists()


def test_local_storage_rejects_path_traversal(tmp_path):
    storage = LocalFilesystemStorage(Settings(local_storage_dir=tmp_path))

    with pytest.raises(StorageError, match="Invalid storage path"):
        storage.upload("../outside.jpg", b"nope", "image/jpeg")
