"""Tigris S3-compatible object storage service for private research PDF persistence."""

from contextlib import contextmanager
from dataclasses import dataclass
import logging
from pathlib import Path
import re
import tempfile
from typing import BinaryIO, Iterator, Protocol

import boto3
from botocore.config import Config
from botocore.exceptions import BotoCoreError, ClientError

from app.core.config import Settings, get_settings
from app.core.exceptions import AppError, ResourceNotFoundError

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class StoredObjectResult:
    """Result returned after storing a PDF object in Tigris."""

    object_key: str
    bucket: str
    etag: str | None = None
    size_bytes: int = 0


class ObjectStorageProtocol(Protocol):
    """Abstract object storage interface decoupling ingestion from S3/Tigris SDK."""

    @property
    def bucket_name(self) -> str: ...

    def build_object_key(self, stored_filename: str) -> str: ...

    def upload_pdf(
        self,
        *,
        object_key: str,
        file_obj: BinaryIO,
        original_filename: str,
        file_hash: str,
        size_bytes: int,
        content_type: str = "application/pdf",
    ) -> StoredObjectResult: ...

    def download_pdf_bytes(self, object_key: str) -> bytes: ...

    @contextmanager
    def download_to_ephemeral_file(self, object_key: str) -> Iterator[Path]: ...

    def delete_pdf(self, object_key: str) -> None: ...

    def object_exists(self, object_key: str) -> bool: ...

    def generate_presigned_download_url(
        self, object_key: str, *, expires_in: int | None = None
    ) -> str: ...

    def check_health(self) -> tuple[bool, str | None]: ...


def _ascii_s3_metadata_value(raw: str, max_len: int = 200) -> str:
    """Sanitize header metadata to safe ASCII as required by S3 HTTP headers."""
    ascii_only = raw.encode("ascii", errors="replace").decode("ascii")
    cleaned = re.sub(r"[\x00-\x1f\x7f]+", "_", ascii_only).strip()
    return (cleaned or "document.pdf")[:max_len]


class TigrisStorageService:
    """S3-compatible Tigris object storage client keeping uploaded PDFs private."""

    def __init__(self, settings: Settings | None = None, *, client=None) -> None:
        self._settings = settings or get_settings()
        self._client = client

    @property
    def bucket_name(self) -> str:
        return self._settings.TIGRIS_BUCKET_NAME

    def build_object_key(self, stored_filename: str) -> str:
        """Build a unique private object key under documents/."""
        clean_name = stored_filename.lstrip("/")
        if clean_name.startswith("documents/"):
            return clean_name
        return f"documents/{clean_name}"

    def _get_client(self):
        if self._client is not None:
            return self._client

        missing = [
            name
            for name, val in (
                ("TIGRIS_ACCESS_KEY_ID", self._settings.TIGRIS_ACCESS_KEY_ID),
                ("TIGRIS_SECRET_ACCESS_KEY", self._settings.TIGRIS_SECRET_ACCESS_KEY),
                ("TIGRIS_ENDPOINT_URL", self._settings.TIGRIS_ENDPOINT_URL),
                ("TIGRIS_BUCKET_NAME", self._settings.TIGRIS_BUCKET_NAME),
            )
            if not val
        ]
        if missing:
            raise AppError(
                f"Tigris object storage configuration missing: {', '.join(missing)}.",
                code="OBJECT_STORAGE_UNAVAILABLE",
                status_code=503,
            )

        self._client = boto3.client(
            "s3",
            endpoint_url=self._settings.TIGRIS_ENDPOINT_URL,
            aws_access_key_id=self._settings.TIGRIS_ACCESS_KEY_ID,
            aws_secret_access_key=self._settings.TIGRIS_SECRET_ACCESS_KEY,
            region_name=self._settings.TIGRIS_REGION,
            config=Config(
                signature_version="s3v4",
                retries={"max_attempts": 3, "mode": "standard"},
            ),
        )
        return self._client

    def upload_pdf(
        self,
        *,
        object_key: str,
        file_obj: BinaryIO,
        original_filename: str,
        file_hash: str,
        size_bytes: int,
        content_type: str = "application/pdf",
    ) -> StoredObjectResult:
        """Upload a validated PDF stream into the private Tigris bucket."""
        client = self._get_client()
        file_obj.seek(0)
        metadata = {
            "original_filename": _ascii_s3_metadata_value(original_filename),
            "sha256": file_hash,
        }
        try:
            client.upload_fileobj(
                file_obj,
                self.bucket_name,
                object_key,
                ExtraArgs={
                    "ContentType": content_type,
                    "Metadata": metadata,
                },
            )
            head = client.head_object(Bucket=self.bucket_name, Key=object_key)
            etag = str(head.get("ETag", "")).strip('"') or None
            logger.info(
                "Uploaded PDF to Tigris object storage",
                extra={
                    "extra_fields": {
                        "bucket": self.bucket_name,
                        "object_key": object_key,
                        "size_bytes": size_bytes,
                    }
                },
            )
            return StoredObjectResult(
                object_key=object_key,
                bucket=self.bucket_name,
                etag=etag,
                size_bytes=size_bytes,
            )
        except (ClientError, BotoCoreError) as exc:
            logger.error(
                "Tigris PDF upload failed",
                extra={"extra_fields": {"bucket": self.bucket_name, "object_key": object_key}},
            )
            raise AppError(
                f"Failed to upload PDF to Tigris object storage: {exc.__class__.__name__}",
                code="OBJECT_STORAGE_UPLOAD_FAILED",
                status_code=503,
            ) from exc

    def download_pdf_bytes(self, object_key: str) -> bytes:
        """Download a PDF object's bytes from Tigris."""
        client = self._get_client()
        try:
            response = client.get_object(Bucket=self.bucket_name, Key=object_key)
            body = response["Body"]
            try:
                return body.read()
            finally:
                body.close()
        except ClientError as exc:
            err_code = str(exc.response.get("Error", {}).get("Code", ""))
            status_code = exc.response.get("ResponseMetadata", {}).get("HTTPStatusCode")
            if err_code in {"404", "NoSuchKey", "NotFound"} or status_code == 404:
                raise ResourceNotFoundError(
                    f"PDF object '{object_key}' not found in Tigris storage.",
                    details={"object_key": object_key},
                ) from exc
            raise AppError(
                f"Failed to download PDF from Tigris: {err_code or exc.__class__.__name__}",
                code="OBJECT_STORAGE_DOWNLOAD_FAILED",
                status_code=503,
            ) from exc
        except BotoCoreError as exc:
            raise AppError(
                f"Tigris download error: {exc.__class__.__name__}",
                code="OBJECT_STORAGE_DOWNLOAD_FAILED",
                status_code=503,
            ) from exc

    @contextmanager
    def download_to_ephemeral_file(self, object_key: str) -> Iterator[Path]:
        """Stream a Tigris object into a short-lived temp file deleted immediately after use."""
        client = self._get_client()
        temp_file = tempfile.NamedTemporaryFile(suffix=".pdf", delete=False)
        temp_path = Path(temp_file.name)
        try:
            try:
                client.download_fileobj(self.bucket_name, object_key, temp_file)
            finally:
                temp_file.close()
            yield temp_path
        except ClientError as exc:
            err_code = str(exc.response.get("Error", {}).get("Code", ""))
            status_code = exc.response.get("ResponseMetadata", {}).get("HTTPStatusCode")
            if err_code in {"404", "NoSuchKey", "NotFound"} or status_code == 404:
                raise ResourceNotFoundError(
                    f"PDF object '{object_key}' not found in Tigris storage.",
                    details={"object_key": object_key},
                ) from exc
            raise AppError(
                f"Failed to download PDF from Tigris: {err_code or exc.__class__.__name__}",
                code="OBJECT_STORAGE_DOWNLOAD_FAILED",
                status_code=503,
            ) from exc
        except BotoCoreError as exc:
            raise AppError(
                f"Tigris download error: {exc.__class__.__name__}",
                code="OBJECT_STORAGE_DOWNLOAD_FAILED",
                status_code=503,
            ) from exc
        finally:
            temp_path.unlink(missing_ok=True)

    def delete_pdf(self, object_key: str) -> None:
        """Delete a PDF object from Tigris."""
        client = self._get_client()
        try:
            client.delete_object(Bucket=self.bucket_name, Key=object_key)
            logger.info(
                "Deleted PDF from Tigris object storage",
                extra={"extra_fields": {"bucket": self.bucket_name, "object_key": object_key}},
            )
        except (ClientError, BotoCoreError) as exc:
            raise AppError(
                f"Failed to delete PDF from Tigris: {exc.__class__.__name__}",
                code="OBJECT_STORAGE_DELETE_FAILED",
                status_code=503,
            ) from exc

    def object_exists(self, object_key: str) -> bool:
        """Check whether an object exists in the private Tigris bucket."""
        client = self._get_client()
        try:
            client.head_object(Bucket=self.bucket_name, Key=object_key)
            return True
        except ClientError as exc:
            err_code = str(exc.response.get("Error", {}).get("Code", ""))
            status_code = exc.response.get("ResponseMetadata", {}).get("HTTPStatusCode")
            if err_code in {"404", "NoSuchKey", "NotFound"} or status_code == 404:
                return False
            raise AppError(
                f"Failed checking object existence in Tigris: {err_code or exc.__class__.__name__}",
                code="OBJECT_STORAGE_UNAVAILABLE",
                status_code=503,
            ) from exc
        except BotoCoreError as exc:
            raise AppError(
                f"Tigris connectivity error: {exc.__class__.__name__}",
                code="OBJECT_STORAGE_UNAVAILABLE",
                status_code=503,
            ) from exc

    def generate_presigned_download_url(
        self, object_key: str, *, expires_in: int | None = None
    ) -> str:
        """Generate a short-lived presigned GET URL for a private PDF object."""
        client = self._get_client()
        ttl = expires_in or self._settings.TIGRIS_PRESIGNED_URL_TTL_SECONDS
        try:
            return str(
                client.generate_presigned_url(
                    "get_object",
                    Params={"Bucket": self.bucket_name, "Key": object_key},
                    ExpiresIn=ttl,
                )
            )
        except (ClientError, BotoCoreError) as exc:
            raise AppError(
                f"Failed generating presigned download URL: {exc.__class__.__name__}",
                code="OBJECT_STORAGE_UNAVAILABLE",
                status_code=503,
            ) from exc

    def check_health(self) -> tuple[bool, str | None]:
        """Verify Tigris bucket reachability without exposing credentials."""
        try:
            client = self._get_client()
            client.head_bucket(Bucket=self.bucket_name)
            return True, None
        except AppError as exc:
            return False, exc.message
        except (ClientError, BotoCoreError) as exc:
            return False, f"Tigris bucket check failed: {exc.__class__.__name__}"
