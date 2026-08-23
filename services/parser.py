"""
parser.py
Extracts text from the handbook PDF, page by page, so every downstream
chunk can be traced back to the exact page it came from.
"""

import re
import unicodedata
from pypdf import PdfReader


def _clean_pdf_text(text: str) -> str:
    """
    Strips icon-font glyph artifacts and PUA characters that some PDF
    generators embed (bullets, form-field icons, etc). These extract as
    stray Unicode "Symbol, Other" (So) or Private Use Area (Co) characters
    and add noise to embeddings if left in place. Real punctuation is
    untouched -- only So/Co category characters are affected.
    """
    cleaned_chars = [
        " " if unicodedata.category(ch) in ("So", "Co") else ch
        for ch in text
    ]
    cleaned = "".join(cleaned_chars)

    cleaned = re.sub(r"[ \t]{2,}", " ", cleaned)
    cleaned = re.sub(r" *\n *", "\n", cleaned)

    return cleaned.strip()


def read_pdf_pages(file_path: str) -> list[dict]:
    """
    Extracts text from a PDF one page at a time.

    Returns a list of {"page_number": int, "text": str} dicts (1-indexed
    page numbers, matching what a human would see/cite in the PDF viewer).
    Pages with no extractable text (e.g. scanned images) are skipped.
    """
    reader = PdfReader(file_path)
    pages = []

    for i, page in enumerate(reader.pages):
        extracted = page.extract_text()

        if not extracted:
            continue

        cleaned = _clean_pdf_text(extracted)

        if cleaned:
            pages.append({
                "page_number": i + 1,
                "text": cleaned
            })

    if not pages:
        raise ValueError(
            "No extractable text found in this PDF. It may be scanned/image-only."
        )

    return pages
