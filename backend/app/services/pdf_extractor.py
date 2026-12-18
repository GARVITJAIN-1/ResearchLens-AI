"""PyMuPDF-based PDF extraction, text normalization, and OCR-need detection."""

import logging
from pathlib import Path
import re
from typing import Any

import pymupdf as fitz

from app.schemas.ingestion import ExtractedPage, PDFExtractionResult

logger = logging.getLogger(__name__)

# Thresholds for identifying scanned image-only PDFs that require OCR.
MIN_TOTAL_CHARS_BEFORE_OCR = 50
MIN_AVG_CHARS_PER_PAGE_WITH_IMAGES = 30


class PDFExtractionError(Exception):
    """Raised when a PDF cannot be opened, parsed, or exceeds page limits."""

    def __init__(self, message: str, *, code: str = "PDF_EXTRACTION_ERROR") -> None:
        super().__init__(message)
        self.message = message
        self.code = code


def clean_extracted_text(raw_text: str) -> str:
    """Normalize whitespace and strip common PDF extraction artifacts."""
    if not raw_text:
        return ""

    # Remove null bytes and non-printable control characters except newline/tab.
    cleaned = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", "", raw_text)
    cleaned = cleaned.replace("\r\n", "\n").replace("\r", "\n")

    # Join words hyphenated across line breaks (e.g., "multi-\ndocument" -> "multidocument" / "multi-document" conservative).
    cleaned = re.sub(r"([A-Za-z]{2,})-\n([a-z]{2,})", r"\1\2", cleaned)

    # Collapse runs of spaces/tabs on each line while preserving paragraph breaks.
    lines = [re.sub(r"[ \t]+", " ", line).strip() for line in cleaned.split("\n")]
    normalized = "\n".join(lines)
    normalized = re.sub(r"\n{3,}", "\n\n", normalized)
    return normalized.strip()


def _sanitize_pdf_metadata(raw_metadata: dict[str, Any] | None) -> dict[str, str]:
    """Coerce raw PyMuPDF metadata values into clean strings without failing on malformed fields."""
    if not isinstance(raw_metadata, dict):
        return {}
    sanitized: dict[str, str] = {}
    for key, val in raw_metadata.items():
        if val is None:
            continue
        try:
            text_val = re.sub(r"[\x00-\x1f\x7f]+", " ", str(val)).strip()
        except Exception:
            continue
        if text_val:
            sanitized[str(key)] = text_val
    return sanitized


def _extract_first_page_blocks(page: fitz.Page) -> list[dict[str, Any]]:
    """Extract font-size annotated text spans from page 1 for title/author heuristics."""
    blocks_summary: list[dict[str, Any]] = []
    try:
        page_dict = page.get_text("dict")
    except Exception:
        return blocks_summary

    for block in page_dict.get("blocks", []):
        if block.get("type") != 0:
            continue
        line_texts: list[str] = []
        max_font_size = 0.0
        for line in block.get("lines", []):
            span_parts: list[str] = []
            for span in line.get("spans", []):
                text = str(span.get("text", "")).strip()
                if text:
                    span_parts.append(text)
                    size = float(span.get("size", 0.0) or 0.0)
                    if size > max_font_size:
                        max_font_size = size
            if span_parts:
                line_texts.append(" ".join(span_parts))
        combined = " ".join(line_texts).strip()
        if combined:
            bbox = block.get("bbox", [0, 0, 0, 0])
            blocks_summary.append(
                {
                    "text": clean_extracted_text(combined),
                    "max_font_size": round(max_font_size, 2),
                    "y0": round(float(bbox[1]), 2) if len(bbox) >= 2 else 0.0,
                }
            )
    return blocks_summary[:40]


class PDFExtractorService:
    """Extracts page-level text, metadata, and OCR indicators from PDFs via PyMuPDF."""

    def extract(self, file_path: Path, *, max_pages: int = 200) -> PDFExtractionResult:
        """Parse a PDF page by page, preserving 1-based page numbers."""
        if not file_path.exists():
            raise PDFExtractionError("Stored PDF file could not be found.", code="FILE_MISSING")

        try:
            doc = fitz.open(str(file_path))
        except Exception as exc:
            raise PDFExtractionError(
                f"Corrupted or unreadable PDF: {exc}",
                code="CORRUPTED_PDF",
            ) from exc

        try:
            if doc.is_encrypted and not doc.authenticate(""):
                raise PDFExtractionError(
                    "Encrypted or password-protected PDFs are not supported.",
                    code="ENCRYPTED_PDF",
                )

            total_pages = int(doc.page_count)
            if total_pages <= 0:
                raise PDFExtractionError("PDF contains zero pages.", code="EMPTY_PDF")

            if total_pages > max_pages:
                raise PDFExtractionError(
                    f"PDF has {total_pages} pages, exceeding the limit of {max_pages} pages.",
                    code="PAGE_LIMIT_EXCEEDED",
                )

            warnings: list[str] = []
            pdf_metadata = _sanitize_pdf_metadata(doc.metadata)
            pages: list[ExtractedPage] = []
            total_characters = 0
            non_empty_pages = 0
            total_images = 0

            for zero_idx in range(total_pages):
                page_number = zero_idx + 1
                try:
                    page = doc.load_page(zero_idx)
                    raw_text = page.get_text("text") or ""
                    image_count = len(page.get_images(full=False))
                    first_page_blocks = (
                        _extract_first_page_blocks(page) if page_number == 1 else []
                    )
                except Exception as exc:
                    raise PDFExtractionError(
                        f"Failed extracting page {page_number}: {exc}",
                        code="PAGE_EXTRACTION_FAILED",
                    ) from exc

                cleaned_text = clean_extracted_text(raw_text)
                cleaned_len = len(cleaned_text)
                is_empty = cleaned_len == 0
                if not is_empty:
                    non_empty_pages += 1
                else:
                    warnings.append(f"Page {page_number} contained no extractable text.")

                total_characters += cleaned_len
                total_images += image_count
                pages.append(
                    ExtractedPage(
                        page_number=page_number,
                        text=cleaned_text,
                        raw_character_count=len(raw_text),
                        cleaned_character_count=cleaned_len,
                        image_count=image_count,
                        is_empty=is_empty,
                        first_page_blocks=first_page_blocks,
                    )
                )

            avg_chars = total_characters / total_pages
            requires_ocr = False
            ocr_reason: str | None = None
            if total_characters < MIN_TOTAL_CHARS_BEFORE_OCR:
                requires_ocr = True
                ocr_reason = (
                    "Document contains minimal extractable text and likely requires OCR."
                )
            elif avg_chars < MIN_AVG_CHARS_PER_PAGE_WITH_IMAGES and total_images >= total_pages:
                requires_ocr = True
                ocr_reason = (
                    "Pages are predominantly image-based with very low text density; OCR required."
                )

            return PDFExtractionResult(
                total_pages=total_pages,
                non_empty_pages=non_empty_pages,
                total_characters=total_characters,
                pages=pages,
                pdf_metadata=pdf_metadata,
                requires_ocr=requires_ocr,
                ocr_reason=ocr_reason,
                warnings=warnings,
            )
        finally:
            doc.close()
