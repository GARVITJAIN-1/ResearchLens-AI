"""Pydantic schemas for PDF extraction, paper metadata heuristics, and chunking."""

from typing import Any, Literal

from pydantic import BaseModel, Field


class ExtractedPage(BaseModel):
    """Extracted and cleaned text for a single 1-based PDF page."""

    page_number: int = Field(ge=1)
    text: str
    raw_character_count: int = Field(ge=0)
    cleaned_character_count: int = Field(ge=0)
    image_count: int = Field(default=0, ge=0)
    is_empty: bool = False
    first_page_blocks: list[dict[str, Any]] = Field(default_factory=list)


class PDFExtractionResult(BaseModel):
    """Structured output of the PyMuPDF extraction service."""

    total_pages: int = Field(ge=0)
    non_empty_pages: int = Field(ge=0)
    total_characters: int = Field(ge=0)
    pages: list[ExtractedPage] = Field(default_factory=list)
    pdf_metadata: dict[str, str] = Field(default_factory=dict)
    requires_ocr: bool = False
    ocr_reason: str | None = None
    warnings: list[str] = Field(default_factory=list)


class FieldProvenance(BaseModel):
    """Source and confidence record for an extracted bibliographic field."""

    source: Literal["pdf_metadata", "first_page_heuristic", "not_found"]
    confidence: Literal["high", "medium", "low"] | None = None


class ExtractedPaperMetadata(BaseModel):
    """Conservative, provenance-backed paper metadata (never fabricated)."""

    title: str | None = None
    authors: list[str] | None = None
    publication_year: int | None = None
    abstract: str | None = None
    provenance: dict[str, FieldProvenance] = Field(default_factory=dict)


class ChunkingConfig(BaseModel):
    """Configuration stored alongside each document ingestion/chunking run."""

    chunk_size: int = Field(ge=100, le=2000)
    chunk_overlap: int = Field(ge=0, le=500)
    tokenizer: str = "heuristic_word_x1.3"
    strategy: str = "page_aware_recursive"


class GeneratedChunk(BaseModel):
    """In-memory chunk produced by the chunking engine prior to DB persistence."""

    chunk_index: int = Field(ge=0)
    page_number: int = Field(ge=1)
    section_name: str | None = None
    content: str
    character_count: int = Field(ge=1)
    token_count: int = Field(ge=1)
    metadata: dict[str, Any] = Field(default_factory=dict)
