"""Unit tests for PDF extraction, metadata heuristics, chunking, and file security."""

import hashlib
from pathlib import Path
import uuid

import pytest

from app.core.exceptions import BadRequestError
from app.services.chunking_service import ChunkingService, estimate_token_count
from app.services.metadata_extractor import MetadataExtractorService
from app.services.pdf_extractor import (
    PDFExtractionError,
    PDFExtractorService,
    clean_extracted_text,
)
from app.services.storage_service import TigrisStorageService
from app.utils.files import (
    sanitize_filename,
    validate_pdf_extension_and_mime,
)
from tests.pdf_fixtures import (
    build_corrupted_pdf_bytes,
    build_minimal_no_metadata_pdf,
    build_pdf_with_blank_page,
    build_research_paper_pdf,
    build_scanned_image_only_pdf,
)


def test_clean_extracted_text_normalizes_artifacts() -> None:
    """Text cleaner strips null bytes, joins soft hyphenations, and collapses whitespace."""
    raw = "Multi-\ndocument\x00   research\t\tanalysis.\r\n\r\n\r\n\r\nSecond   paragraph."
    cleaned = clean_extracted_text(raw)

    assert "\x00" not in cleaned
    assert "Multidocument research analysis." in cleaned
    assert "\n\n\n" not in cleaned
    assert "Second paragraph." in cleaned


def test_pdf_extractor_preserves_1_based_pages_and_empty_pages(tmp_path: Path) -> None:
    """PDFExtractorService extracts 1-based pages and records warnings for blank pages."""
    pdf_path = tmp_path / "blank_mid.pdf"
    pdf_path.write_bytes(build_pdf_with_blank_page())

    result = PDFExtractorService().extract(pdf_path, max_pages=50)

    assert result.total_pages == 3
    assert result.non_empty_pages == 2
    assert [p.page_number for p in result.pages] == [1, 2, 3]
    assert result.pages[1].is_empty is True
    assert result.pages[1].text == ""
    assert any("Page 2" in w for w in result.warnings)
    assert result.requires_ocr is False


def test_pdf_extractor_detects_scanned_pdf_needing_ocr(tmp_path: Path) -> None:
    """Image-only PDFs with minimal extractable text are flagged requires_ocr=True."""
    pdf_path = tmp_path / "scanned.pdf"
    pdf_path.write_bytes(build_scanned_image_only_pdf())

    result = PDFExtractorService().extract(pdf_path, max_pages=50)

    assert result.total_pages == 1
    assert result.requires_ocr is True
    assert result.ocr_reason is not None


def test_pdf_extractor_rejects_corrupted_pdf_and_page_limit(tmp_path: Path) -> None:
    """Corrupted PDFs and page-limit violations raise PDFExtractionError."""
    corrupted = tmp_path / "corrupt.pdf"
    corrupted.write_bytes(build_corrupted_pdf_bytes())

    with pytest.raises(PDFExtractionError) as exc_info:
        PDFExtractorService().extract(corrupted, max_pages=50)
    assert exc_info.value.code in {"CORRUPTED_PDF", "EMPTY_PDF"}

    valid = tmp_path / "three_pages.pdf"
    valid.write_bytes(build_research_paper_pdf())

    with pytest.raises(PDFExtractionError, match="exceeding the limit"):
        PDFExtractorService().extract(valid, max_pages=2)


def test_metadata_extractor_extracts_and_never_fabricates(tmp_path: Path) -> None:
    """MetadataExtractorService uses PDF metadata/heuristics and leaves missing fields None."""
    rich_pdf = tmp_path / "rich.pdf"
    rich_pdf.write_bytes(build_research_paper_pdf(include_pdf_metadata=False))
    rich_extraction = PDFExtractorService().extract(rich_pdf)
    rich_meta = MetadataExtractorService().extract(rich_extraction)

    assert rich_meta.title == "Hybrid Retrieval Architectures for Scientific Literature"
    assert rich_meta.authors == ["Ada Lovelace", "Alan Turing"]
    assert rich_meta.publication_year == 2024
    assert rich_meta.abstract is not None
    assert "page-aware recursive chunking" in rich_meta.abstract
    assert rich_meta.provenance["title"].source == "first_page_heuristic"

    sparse_pdf = tmp_path / "sparse.pdf"
    sparse_pdf.write_bytes(build_minimal_no_metadata_pdf())
    sparse_extraction = PDFExtractorService().extract(sparse_pdf)
    sparse_meta = MetadataExtractorService().extract(sparse_extraction)

    assert sparse_meta.authors is None
    assert sparse_meta.publication_year is None
    assert sparse_meta.abstract is None
    assert sparse_meta.provenance["abstract"].source == "not_found"


@pytest.mark.parametrize("chunk_size,overlap", [(300, 50), (500, 100), (800, 100)])
def test_chunking_service_presets_and_page_provenance(
    tmp_path: Path, chunk_size: int, overlap: int
) -> None:
    """ChunkingService supports 300/500/800 presets, avoids empty chunks, and keeps page provenance."""
    pdf_path = tmp_path / "paper.pdf"
    pdf_path.write_bytes(build_research_paper_pdf(repeat_body_paragraphs=8))
    extraction = PDFExtractorService().extract(pdf_path)

    doc_id = uuid.uuid4()
    chunker = ChunkingService()
    config = chunker.build_config(chunk_size=chunk_size, chunk_overlap=overlap)
    chunks = chunker.chunk_pages(document_id=doc_id, pages=extraction.pages, config=config)

    assert len(chunks) >= 3
    assert [c.chunk_index for c in chunks] == list(range(len(chunks)))

    for chunk in chunks:
        assert chunk.content.strip() != ""
        assert chunk.character_count == len(chunk.content)
        assert chunk.token_count == estimate_token_count(chunk.content)
        assert chunk.page_number in {1, 2, 3}
        assert chunk.metadata["chunking_config"]["chunk_size"] == chunk_size
        assert chunk.metadata["chunking_config"]["chunk_overlap"] == overlap

    page1_text = " ".join(c.content for c in chunks if c.page_number == 1)
    page2_text = " ".join(c.content for c in chunks if c.page_number == 2)
    page3_text = " ".join(c.content for c in chunks if c.page_number == 3)
    assert "ALPHA_PAGE_ONE" in page1_text and "BETA_PAGE_TWO" not in page1_text
    assert "BETA_PAGE_TWO" in page2_text and "GAMMA_PAGE_THREE" not in page2_text
    assert "GAMMA_PAGE_THREE" in page3_text


def test_file_security_and_checksum_helpers() -> None:
    """Path traversal attempts, invalid extensions/MIMEs, and Tigris object keys work safely."""
    assert sanitize_filename("../../etc/passwd.pdf") == "passwd.pdf"
    assert sanitize_filename(r"C:\Users\Evil\..\secret.pdf") == "secret.pdf"

    assert validate_pdf_extension_and_mime("paper.pdf", "application/pdf") == "application/pdf"
    with pytest.raises(BadRequestError, match="extension"):
        validate_pdf_extension_and_mime("paper.exe", "application/pdf")
    with pytest.raises(BadRequestError, match="MIME"):
        validate_pdf_extension_and_mime("paper.pdf", "text/plain")

    storage = TigrisStorageService()
    assert storage.build_object_key("abc123.pdf") == "documents/abc123.pdf"
    assert storage.build_object_key("/documents/abc123.pdf") == "documents/abc123.pdf"

    sample = build_research_paper_pdf()
    assert len(hashlib.sha256(sample).hexdigest()) == 64
