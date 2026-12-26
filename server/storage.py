from __future__ import annotations

import os
from pathlib import Path
from typing import Any, TYPE_CHECKING

from .config import Settings

if TYPE_CHECKING:
    from botocore.client import BaseClient


class StorageError(RuntimeError):
    """Raised when private object storage cannot complete an operation."""


class StorageNotConfiguredError(StorageError):
    pass


class LocalFilesystemStorage:
    """Private local storage for development; files are served through an authenticated API route."""

    def __init__(self, settings: Settings) -> None:
        self.root = Path(settings.local_storage_dir).resolve()
        self.public_url = settings.local_storage_public_url
        self.root.mkdir(parents=True, exist_ok=True)

    def _safe_path(self, path: str) -> Path:
        candidate = (self.root / path).resolve()
        if candidate != self.root and self.root not in candidate.parents:
            raise StorageError("Invalid storage path.")
        return candidate

    def upload(self, path: str, contents: bytes, content_type: str) -> None:
        del content_type
        target = self._safe_path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        temporary = target.with_name(f".{target.name}.tmp")
        try:
            temporary.write_bytes(contents)
            os.replace(temporary, target)
        except OSError as exc:
            if temporary.exists():
                temporary.unlink()
            raise StorageError("Unable to store the assessment image.") from exc

    def delete(self, path: str) -> None:
        target = self._safe_path(path)
        try:
            if target.exists():
                target.unlink()
        except OSError as exc:
            raise StorageError("Unable to remove the assessment image.") from exc

    def signed_url(self, path: str, expires_in: int) -> str:
        del expires_in
        from urllib.parse import quote
        return f"{self.public_url}/api/storage/{quote(path, safe='')}"

    def read(self, path: str) -> bytes:
        try:
            return self._safe_path(path).read_bytes()
        except OSError as exc:
            raise StorageError("Unable to read the assessment image.") from exc


class S3CompatibleStorage:
    """Private object storage using the standard S3 API and presigned URLs."""

    def __init__(self, settings: Settings, client: "BaseClient | None" = None) -> None:
        if not settings.s3_bucket or not settings.s3_endpoint_url:
            raise StorageNotConfiguredError("S3 storage bucket and endpoint are not configured.")
        if client is None:
            try:
                import boto3
            except ImportError as exc:
                raise StorageNotConfiguredError("Install boto3 to enable S3-compatible image storage.") from exc
            client = boto3.client(
                "s3",
                endpoint_url=settings.s3_endpoint_url,
                region_name=settings.s3_region,
                aws_access_key_id=settings.s3_access_key_id,
                aws_secret_access_key=settings.s3_secret_access_key,
                config=boto3.session.Config(s3={'addressing_style': 'path'}),
            )
        self.client = client
        self.bucket = settings.s3_bucket

    @staticmethod
    def _validate_key(path: str) -> str:
        if not path or path.startswith("/") or "\\" in path or any(part in {"", ".", ".."} for part in path.split("/")):
            raise StorageError("Invalid storage path.")
        return path

    def upload(self, path: str, contents: bytes, content_type: str) -> None:
        key = self._validate_key(path)
        try:
            self.client.put_object(
                Bucket=self.bucket,
                Key=key,
                Body=contents,
                ContentType=content_type,
            )
        except Exception as exc:
            raise StorageError("Unable to store the assessment image.") from exc

    def delete(self, path: str) -> None:
        key = self._validate_key(path)
        try:
            self.client.delete_object(Bucket=self.bucket, Key=key)
        except Exception as exc:
            raise StorageError("Unable to remove the assessment image.") from exc

    def signed_url(self, path: str, expires_in: int) -> str:
        key = self._validate_key(path)
        try:
            return str(self.client.generate_presigned_url(
                "get_object",
                Params={"Bucket": self.bucket, "Key": key},
                ExpiresIn=expires_in,
            ))
        except Exception as exc:
            raise StorageError("Unable to create an image URL.") from exc

    def read(self, path: str) -> bytes:
        key = self._validate_key(path)
        try:
            response: Any = self.client.get_object(Bucket=self.bucket, Key=key)
            return response["Body"].read()
        except Exception as exc:
            raise StorageError("Unable to read the assessment image.") from exc
