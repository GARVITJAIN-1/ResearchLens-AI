"""Conservative bibliographic metadata extraction using PDF metadata and page-1 heuristics."""

from datetime import datetime, timezone
import re

from app.schemas.ingestion import (
    ExtractedPaperMetadata,
    FieldProvenance,
    PDFExtractionResult,
)

_JUNK_TITLE_PATTERNS = (
    re.compile(r"^untitled", re.IGNORECASE),
    re.compile(r"^microsoft word\b", re.IGNORECASE),
    re.compile(r"^latex\b", re.IGNORECASE),
    re.compile(r"^slide\s*\d+$", re.IGNORECASE),
    re.compile(r"\.pdf$", re.IGNORECASE),
)

_JUNK_AUTHOR_TERMS = frozenset(
    {"admin", "administrator", "user", "owner", "unknown", "latex", "microsoft", "author"}
)

_ABSTRACT_PATTERN = re.compile(
    r"(?:^|\n)\s*(?:abstract|summary)\s*[:.\-]?\s*\n?(?P<body>.+?)(?=\n\s*(?:"
    r"(?:1\.?\s+)?introduction|keywords|index terms|ccs concepts|1\.\s+[A-Z]|I\.\s+[A-Z]"
    r")\b|\Z)",
    re.IGNORECASE | re.DOTALL,
)

_YEAR_HINT_PATTERNS = (
    re.compile(r"arXiv\s*:\s*(\d{2})\d{2}\.\d{4,5}", re.IGNORECASE),
    re.compile(r"(?:©|copyright|\bpublished\b|\bproceedings\b|\bpreprint\b)[^\n]{0,40}\b(19[6-9]\d|20[0-3]\d)\b", re.IGNORECASE),
    re.compile(r"\b(19[8-9]\d|20[0-3]\d)\b"),
)


def _is_valid_title_candidate(candidate: str) -> bool:
    text = re.sub(r"\s+", " ", candidate).strip()
    if len(text) < 6 or len(text) > 350:
        return False
    if any(pattern.search(text) for pattern in _JUNK_TITLE_PATTERNS):
        return False
    if text.lower().startswith(("http://", "https://", "arxiv:", "doi:")):
        return False
    alpha_chars = sum(1 for ch in text if ch.isalpha())
    return alpha_chars >= 5


def _parse_authors_string(raw: str) -> list[str]:
    normalized = re.sub(r"\s+", " ", raw).strip()
    if not normalized:
        return []
    parts = re.split(r"\s*(?:;|,|\band\b)\s*", normalized)
    authors: list[str] = []
    for part in parts:
        cleaned = part.strip(" .,;:*†‡0123456789")
        if len(cleaned) < 3 or len(cleaned) > 80:
            continue
        if cleaned.lower() in _JUNK_AUTHOR_TERMS:
            continue
        if "@" in cleaned or cleaned.lower().startswith(("http", "university", "department")):
            continue
        if any(ch.isalpha() for ch in cleaned):
            authors.append(cleaned)
    return authors[:20]


def _extract_year_from_pdf_date(raw_date: str | None) -> int | None:
    if not raw_date:
        return None
    match = re.search(r"(?:D:)?(19[6-9]\d|20[0-3]\d)", raw_date)
    if not match:
        return None
    year = int(match.group(1))
    current_max = datetime.now(timezone.utc).year + 1
    return year if 1960 <= year <= current_max else None


class MetadataExtractorService:
    """Extracts paper title, authors, publication year, and abstract conservatively."""

    def extract(self, extraction: PDFExtractionResult) -> ExtractedPaperMetadata:
        """Extract metadata without fabricating missing values or calling an LLM."""
        first_page = extraction.pages[0] if extraction.pages else None
        first_page_text = first_page.text if first_page else ""
        first_page_blocks = first_page.first_page_blocks if first_page else []
        pdf_meta = extraction.pdf_metadata

        provenance: dict[str, FieldProvenance] = {}

        # 1. Title
        title: str | None = None
        meta_title = pdf_meta.get("title", "")
        if meta_title and _is_valid_title_candidate(meta_title):
            title = re.sub(r"\s+", " ", meta_title).strip()
            provenance["title"] = FieldProvenance(source="pdf_metadata", confidence="high")
        else:
            title_candidate = self._heuristic_title(first_page_blocks, first_page_text)
            if title_candidate:
                title = title_candidate
                provenance["title"] = FieldProvenance(
                    source="first_page_heuristic", confidence="medium"
                )
            else:
                provenance["title"] = FieldProvenance(source="not_found")

        # 2. Authors
        authors: list[str] | None = None
        meta_author = pdf_meta.get("author", "")
        parsed_meta_authors = _parse_authors_string(meta_author) if meta_author else []
        if parsed_meta_authors:
            authors = parsed_meta_authors
            provenance["authors"] = FieldProvenance(source="pdf_metadata", confidence="high")
        else:
            heuristic_authors = self._heuristic_authors(first_page_text, title)
            if heuristic_authors:
                authors = heuristic_authors
                provenance["authors"] = FieldProvenance(
                    source="first_page_heuristic", confidence="medium"
                )
            else:
                provenance["authors"] = FieldProvenance(source="not_found")

        # 3. Publication Year
        publication_year, year_prov = self._extract_publication_year(first_page_text, pdf_meta)
        provenance["publication_year"] = year_prov

        # 4. Abstract
        abstract = self._extract_abstract(extraction)
        if abstract:
            provenance["abstract"] = FieldProvenance(
                source="first_page_heuristic", confidence="high"
            )
        else:
            provenance["abstract"] = FieldProvenance(source="not_found")

        return ExtractedPaperMetadata(
            title=title,
            authors=authors,
            publication_year=publication_year,
            abstract=abstract,
            provenance=provenance,
        )

    def _heuristic_title(
        self, blocks: list[dict], first_page_text: str
    ) -> str | None:
        # Prefer the largest font-size block near the top half of page 1.
        top_blocks = [b for b in blocks if float(b.get("y0", 0.0)) <= 350.0]
        ranked = sorted(
            top_blocks,
            key=lambda b: (-float(b.get("max_font_size", 0.0)), float(b.get("y0", 0.0))),
        )
        for block in ranked:
            candidate = str(block.get("text", "")).strip()
            if candidate.lower().startswith(("abstract", "introduction", "arxiv:")):
                continue
            if _is_valid_title_candidate(candidate):
                return re.sub(r"\s+", " ", candidate).strip()

        # Fallback: first clean non-header line before Abstract.
        for line in first_page_text.splitlines()[:8]:
            line_clean = line.strip()
            if line_clean.lower().startswith(("abstract", "arxiv:", "preprint")):
                continue
            if _is_valid_title_candidate(line_clean):
                return line_clean
        return None

    def _heuristic_authors(self, first_page_text: str, title: str | None) -> list[str] | None:
        if not first_page_text:
            return None
        lines = [line.strip() for line in first_page_text.splitlines() if line.strip()]
        start_idx = 0
        if title:
            for idx, line in enumerate(lines[:10]):
                if title[:30].lower() in line.lower():
                    start_idx = idx + 1
                    break

        candidate_lines: list[str] = []
        for line in lines[start_idx : start_idx + 6]:
            if re.match(r"^(abstract|keywords|index terms|1\.?\s+introduction)\b", line, re.I):
                break
            lowered = line.lower()
            if (
                "@" in line
                or "university" in lowered
                or "institute" in lowered
                or lowered.startswith(("arxiv:", "doi:", "preprint", "published", "copyright", "©"))
                or re.search(r"\b\d{4}\b", line)
            ):
                continue
            if len(line) <= 160 and not line.endswith("."):
                candidate_lines.append(line)

        if not candidate_lines:
            return None

        parsed = _parse_authors_string(", ".join(candidate_lines[:2]))
        # Require at least one multi-word personal name to reduce false positives.
        valid_names = [name for name in parsed if " " in name]
        return valid_names or None

    def _extract_publication_year(
        self, first_page_text: str, pdf_meta: dict[str, str]
    ) -> tuple[int | None, FieldProvenance]:
        current_max = datetime.now(timezone.utc).year + 1
        header_window = first_page_text[:1500]

        # Pattern 1: arXiv YYMM identifier -> 20YY
        arxiv_match = _YEAR_HINT_PATTERNS[0].search(header_window)
        if arxiv_match:
            yr = 2000 + int(arxiv_match.group(1))
            if 2007 <= yr <= current_max:
                return yr, FieldProvenance(source="first_page_heuristic", confidence="high")

        # Pattern 2: Explicit copyright/published/preprint year
        explicit_match = _YEAR_HINT_PATTERNS[1].search(header_window)
        if explicit_match:
            yr = int(explicit_match.group(1))
            if 1960 <= yr <= current_max:
                return yr, FieldProvenance(source="first_page_heuristic", confidence="high")

        # Pattern 3: Standalone plausible year in first-page header/footer
        header_year = _YEAR_HINT_PATTERNS[2].search(header_window)
        if header_year:
            yr = int(header_year.group(1))
            if 1980 <= yr <= current_max:
                return yr, FieldProvenance(source="first_page_heuristic", confidence="medium")

        # Fallback: PDF creationDate / modDate
        for date_key in ("creationDate", "modDate"):
            yr = _extract_year_from_pdf_date(pdf_meta.get(date_key))
            if yr is not None:
                return yr, FieldProvenance(source="pdf_metadata", confidence="low")

        return None, FieldProvenance(source="not_found")

    def _extract_abstract(self, extraction: PDFExtractionResult) -> str | None:
        pages_text = "\n\n".join(page.text for page in extraction.pages[:2] if page.text)
        if not pages_text:
            return None

        match = _ABSTRACT_PATTERN.search(pages_text)
        if not match:
            return None

        body = re.sub(r"\s+", " ", match.group("body")).strip()
        if len(body) < 40 or len(body) > 4000:
            return None
        return body
