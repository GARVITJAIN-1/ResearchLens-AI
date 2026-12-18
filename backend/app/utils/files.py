"""Secure PDF upload validation, streaming hashing, and ephemeral buffering."""

from dataclasses import dataclass
import hashlib
from pathlib import PurePosixPath, PureWindowsPath
import re
import tempfile
from typing import BinaryIO
import uuid

from fastapi import UploadFile

from app.core.exceptions import BadRequestError, PayloadTooLargeError

PDF_MAGIC_SIGNATURE = b"%PDF-"
ALLOWED_PDF_MIME_TYPES = frozenset({"application/pdf", "application/x-pdf"})
STREAM_CHUNK_SIZE = 64 * 1024  # 64 KB chunks
SPOOL_MAX_MEMORY_BYTES = 5 * 1024 * 1024  # Spill to ephemeral OS temp file above 5 MB


@dataclass
class ValidatedUploadStream:
    """Validated PDF upload buffered ephemerally before Tigris upload."""

    original_filename: str
    stored_filename: str
    file_hash: str
    file_size: int
    mime_type: str
    file_obj: BinaryIO

    def close(self) -> None:
        self.file_obj.close()


def sanitize_filename(raw_filename: str | None) -> str:
    """Extract a safe basename from a user-supplied filename without path components."""
    if not raw_filename:
        return "untitled.pdf"
    posix_name = PurePosixPath(raw_filename).name
    base_name = PureWindowsPath(posix_name).name
    cleaned = re.sub(r"[\x00-\x1f\x7f]+", "", base_name).strip()
    cleaned = re.sub(r"[^A-Za-z0-9._\- ()]+", "_", cleaned)
    if not cleaned or cleaned in {".", ".."}:
        return "untitled.pdf"
    return cleaned[:255]


def validate_pdf_extension_and_mime(filename: str, content_type: str | None) -> str:
    """Verify .pdf extension and permitted MIME type."""
    if not filename.lower().endswith(".pdf"):
        raise BadRequestError(
            f"File '{filename}' must have a .pdf extension.",
            code="INVALID_FILE_EXTENSION",
            details={"filename": filename},
        )

    normalized_mime = (content_type or "").split(";")[0].strip().lower()
    if normalized_mime not in ALLOWED_PDF_MIME_TYPES:
        raise BadRequestError(
            f"Unsupported MIME type '{normalized_mime or 'unknown'}' for '{filename}'. Expected application/pdf.",
            code="INVALID_MIME_TYPE",
            details={"filename": filename, "mime_type": normalized_mime},
        )
    return normalized_mime


async def stream_and_validate_pdf_upload(
    upload_file: UploadFile,
    *,
    max_size_bytes: int,
) -> ValidatedUploadStream:
    """Stream an UploadFile into an ephemeral spooled stream while validating size, signature, and SHA-256."""
    original_filename = sanitize_filename(upload_file.filename)
    mime_type = validate_pdf_extension_and_mime(original_filename, upload_file.content_type)
    stored_filename = f"{uuid.uuid4().hex}.pdf"

    spooled = tempfile.SpooledTemporaryFile(max_size=SPOOL_MAX_MEMORY_BYTES, mode="w+b")
    hasher = hashlib.sha256()
    total_bytes = 0
    header_checked = False
    header_buffer = bytearray()

    try:
        while True:
            chunk = await upload_file.read(STREAM_CHUNK_SIZE)
            if not chunk:
                break

            total_bytes += len(chunk)
            if total_bytes > max_size_bytes:
                raise PayloadTooLargeError(
                    f"File '{original_filename}' exceeds maximum upload size of {max_size_bytes // (1024 * 1024)} MB.",
                    details={
                        "filename": original_filename,
                        "max_size_bytes": max_size_bytes,
                    },
                )

            if not header_checked:
                header_buffer.extend(chunk[: len(PDF_MAGIC_SIGNATURE)])
                if len(header_buffer) >= len(PDF_MAGIC_SIGNATURE):
                    if bytes(header_buffer[: len(PDF_MAGIC_SIGNATURE)]) != PDF_MAGIC_SIGNATURE:
                        raise BadRequestError(
                            f"File '{original_filename}' does not have a valid PDF signature.",
                            code="INVALID_PDF_SIGNATURE",
                            details={"filename": original_filename},
                        )
                    header_checked = True

            hasher.update(chunk)
            spooled.write(chunk)

        if total_bytes == 0:
            raise BadRequestError(
                f"File '{original_filename}' is empty.",
                code="EMPTY_FILE",
                details={"filename": original_filename},
            )

        if not header_checked:
            raise BadRequestError(
                f"File '{original_filename}' is too small to be a valid PDF.",
                code="INVALID_PDF_SIGNATURE",
                details={"filename": original_filename},
            )

        spooled.seek(0)
        return ValidatedUploadStream(
            original_filename=original_filename,
            stored_filename=stored_filename,
            file_hash=hasher.hexdigest(),
            file_size=total_bytes,
            mime_type=mime_type,
            file_obj=spooled,
        )
    except Exception:
        spooled.close()
        raise
