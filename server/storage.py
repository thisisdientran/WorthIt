from __future__ import annotations

from typing import Any, TYPE_CHECKING

from .config import Settings

if TYPE_CHECKING:
    from supabase import Client


class StorageError(RuntimeError):
    """Raised when private object storage cannot complete an operation."""


class StorageNotConfiguredError(StorageError):
    pass


class SupabaseStorage:
    def __init__(self, settings: Settings, client: "Client | None" = None) -> None:
        if client is None:
            if not settings.supabase_url or not settings.supabase_service_role_key:
                raise StorageNotConfiguredError("Supabase storage credentials are not configured.")
            try:
                from supabase import create_client
            except ImportError as exc:
                raise StorageNotConfiguredError("Install the supabase package to enable persistent image storage.") from exc
            client = create_client(settings.supabase_url, settings.supabase_service_role_key)
        self.client = client
        self.bucket = settings.supabase_storage_bucket

    def upload(self, path: str, contents: bytes, content_type: str) -> None:
        try:
            self.client.storage.from_(self.bucket).upload(
                path,
                contents,
                {"content-type": content_type, "upsert": "false"},
            )
        except Exception as exc:
            raise StorageError("Unable to store the assessment image.") from exc

    def delete(self, path: str) -> None:
        try:
            self.client.storage.from_(self.bucket).remove([path])
        except Exception as exc:
            raise StorageError("Unable to remove the assessment image.") from exc

    def signed_url(self, path: str, expires_in: int) -> str:
        try:
            result: Any = self.client.storage.from_(self.bucket).create_signed_url(path, expires_in)
            if isinstance(result, dict):
                return str(result.get("signedURL") or result.get("signedUrl") or result.get("signed_url"))
            return str(getattr(result, "signed_url", result))
        except Exception as exc:
            raise StorageError("Unable to create an image URL.") from exc
