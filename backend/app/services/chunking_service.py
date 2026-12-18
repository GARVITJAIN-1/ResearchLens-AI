"""Page-aware, embedding-independent text chunking engine."""

import math
import re
import uuid

from langchain_text_splitters import RecursiveCharacterTextSplitter

from app.schemas.ingestion import ChunkingConfig, ExtractedPage, GeneratedChunk

SUPPORTED_CHUNK_SIZE_PRESETS = (300, 500, 800)
SUPPORTED_OVERLAP_PRESETS = (50, 100)

_SECTION_HEADING_PATTERN = re.compile(
    r"^(?:"
    r"(?:\d+(?:\.\d+)*\.?\s+|[IVXLCDM]+\.\s+)?[A-Z][A-Za-z0-9 ,\-/:]{2,60}"
    r")$"
)

_KNOWN_ACADEMIC_SECTIONS = (
    "abstract",
    "introduction",
    "background",
    "related work",
    "methodology",
    "methods",
    "materials and methods",
    "experimental setup",
    "experiments",
    "evaluation",
    "results",
    "discussion",
    "limitations",
    "conclusion",
    "conclusions",
    "future work",
    "acknowledgments",
    "acknowledgements",
    "references",
    "appendix",
)


def estimate_token_count(text: str) -> int:
    """Estimate token count deterministically without requiring external tokenizer downloads."""
    stripped = text.strip()
    if not stripped:
        return 0
    word_count = len(stripped.split())
    return max(1, math.ceil(word_count * 1.3))


def detect_page_section(page_text: str, current_section: str | None) -> str | None:
    """Detect an academic section heading on a page while carrying forward prior sections."""
    for raw_line in page_text.splitlines()[:12]:
        line = raw_line.strip()
        if not line or len(line) > 75:
            continue
        lowered = re.sub(r"^(?:\d+(?:\.\d+)*\.?\s+|[IVXLCDM]+\.\s+)", "", line).strip().lower()
        if lowered in _KNOWN_ACADEMIC_SECTIONS:
            return line
        if _SECTION_HEADING_PATTERN.match(line) and any(
            lowered.startswith(sec) for sec in _KNOWN_ACADEMIC_SECTIONS
        ):
            return line
    return current_section


class ChunkingService:
    """Splits extracted PDF pages into page-provenance-preserving chunks."""

    def build_config(
        self,
        *,
        chunk_size: int = 500,
        chunk_overlap: int = 50,
    ) -> ChunkingConfig:
        """Validate and construct a ChunkingConfig snapshot."""
        if chunk_overlap >= chunk_size:
            raise ValueError("chunk_overlap must be smaller than chunk_size.")
        return ChunkingConfig(chunk_size=chunk_size, chunk_overlap=chunk_overlap)

    def chunk_pages(
        self,
        *,
        document_id: uuid.UUID,
        pages: list[ExtractedPage],
        config: ChunkingConfig,
    ) -> list[GeneratedChunk]:
        """Split extracted pages without crossing page boundaries or creating empty chunks."""
        splitter = RecursiveCharacterTextSplitter(
            chunk_size=config.chunk_size,
            chunk_overlap=config.chunk_overlap,
            length_function=estimate_token_count,
            separators=["\n\n", "\n", ". ", "? ", "! ", "; ", ", ", " ", ""],
            keep_separator="end",
        )

        generated: list[GeneratedChunk] = []
        chunk_index = 0
        current_section: str | None = None

        for page in pages:
            if page.is_empty or not page.text.strip():
                continue

            current_section = detect_page_section(page.text, current_section)
            raw_pieces = splitter.split_text(page.text)

            for piece in raw_pieces:
                cleaned_piece = piece.strip()
                if not cleaned_piece:
                    continue

                char_count = len(cleaned_piece)
                token_count = estimate_token_count(cleaned_piece)
                if token_count == 0:
                    continue

                generated.append(
                    GeneratedChunk(
                        chunk_index=chunk_index,
                        page_number=page.page_number,
                        section_name=current_section,
                        content=cleaned_piece,
                        character_count=char_count,
                        token_count=token_count,
                        metadata={
                            "document_id": str(document_id),
                            "page_number": page.page_number,
                            "chunk_index": chunk_index,
                            "section_name": current_section,
                            "chunking_config": config.model_dump(),
                        },
                    )
                )
                chunk_index += 1

        return generated
