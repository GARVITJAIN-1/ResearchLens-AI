"""Programmatic PDF fixture builders using PyMuPDF for automated tests."""

import pymupdf as fitz


def build_research_paper_pdf(
    *,
    title: str = "Hybrid Retrieval Architectures for Scientific Literature",
    authors: str = "Ada Lovelace, Alan Turing",
    year_hint: str = "arXiv:2405.01234v1 [cs.IR] 2024",
    include_pdf_metadata: bool = True,
    repeat_body_paragraphs: int = 8,
) -> bytes:
    """Generate a multi-page academic-style PDF in memory."""
    doc = fitz.open()
    if include_pdf_metadata:
        doc.set_metadata({"title": title, "author": authors, "creationDate": "D:20240501120000Z"})

    # Page 1: Title, authors, abstract, introduction
    page1 = doc.new_page()
    page1.insert_text((72, 72), title, fontsize=16)
    page1.insert_text((72, 102), authors, fontsize=11)
    page1.insert_text((72, 122), year_hint, fontsize=9)

    abstract_text = (
        "Abstract\n"
        "We present a multi-document ingestion and retrieval benchmark for academic PDFs. "
        "Our evaluation demonstrates that page-aware recursive chunking preserves citation "
        "provenance across complex multi-column manuscripts while reducing context fragmentation."
    )
    page1.insert_textbox(fitz.Rect(72, 150, 520, 290), abstract_text, fontsize=10.5)

    intro_paragraphs = "\n\n".join(
        f"1. Introduction\nPage one marker token ALPHA_PAGE_ONE. "
        f"Scientific literature synthesis requires accurate extraction of claims and citations "
        f"from dense technical reports. Paragraph {i} discusses reproducible evaluation metrics."
        if i == 0
        else f"Additional introduction analysis paragraph {i} on page one examining retrieval quality "
        f"and deterministic text normalization across academic domains."
        for i in range(repeat_body_paragraphs)
    )
    page1.insert_textbox(fitz.Rect(72, 270, 520, 780), intro_paragraphs, fontsize=8.5)

    # Page 2: Methodology
    page2 = doc.new_page()
    method_paragraphs = "2. Methodology\nPage two marker token BETA_PAGE_TWO.\n\n" + "\n\n".join(
        f"Methodology section paragraph {i} evaluates chunk sizes of 300, 500, and 800 tokens "
        f"with sentence-boundary preservation and overlap windows of 50 or 100 tokens."
        for i in range(repeat_body_paragraphs)
    )
    page2.insert_textbox(fitz.Rect(72, 60, 520, 780), method_paragraphs, fontsize=8.5)

    # Page 3: Conclusion
    page3 = doc.new_page()
    conclusion_text = (
        "3. Conclusion\nPage three marker token GAMMA_PAGE_THREE.\n\n"
        "We conclude that deterministic metadata heuristics combined with page-scoped chunking "
        "provide a dependable foundation for downstream hybrid retrieval systems."
    )
    page3.insert_textbox(fitz.Rect(72, 72, 520, 400), conclusion_text, fontsize=10)

    pdf_bytes = doc.tobytes()
    doc.close()
    return pdf_bytes


def build_pdf_with_blank_page() -> bytes:
    """Generate a 3-page PDF where page 2 is completely empty."""
    doc = fitz.open()
    p1 = doc.new_page()
    p1.insert_text((72, 72), "Page one has valid research content for testing empty pages.", fontsize=11)
    doc.new_page()  # Blank page 2
    p3 = doc.new_page()
    p3.insert_text((72, 72), "Page three resumes content after a blank middle page.", fontsize=11)
    data = doc.tobytes()
    doc.close()
    return data


def build_scanned_image_only_pdf() -> bytes:
    """Generate a PDF containing only a raster image and zero extractable text."""
    doc = fitz.open()
    page = doc.new_page()
    pix = fitz.Pixmap(fitz.csRGB, fitz.IRect(0, 0, 120, 120), False)
    pix.set_rect(pix.irect, (200, 210, 220))
    page.insert_image(fitz.Rect(50, 50, 300, 300), pixmap=pix)
    data = doc.tobytes()
    doc.close()
    return data


def build_minimal_no_metadata_pdf() -> bytes:
    """Generate a valid PDF with no title/author/abstract/year metadata."""
    doc = fitz.open()
    doc.set_metadata({"title": "Untitled", "author": "admin"})
    page = doc.new_page()
    page.insert_text(
        (72, 72),
        "Some raw experimental notes recorded in the lab without formal bibliographic headers "
        "or an abstract section anywhere in the document body.",
        fontsize=10,
    )
    data = doc.tobytes()
    doc.close()
    return data


def build_corrupted_pdf_bytes() -> bytes:
    """Return bytes starting with %PDF- signature but invalid PDF body."""
    return b"%PDF-1.4\n1 0 obj\n<< /Corrupted true >>\ngarbage-not-a-valid-xref-table"
