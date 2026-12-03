"""
pdf_processor.py — PDF text extraction and chunking for CourseSimplifier.

Uses PyPDF for text extraction. Architecture is OCR-ready: add an OCR backend
(e.g. pytesseract) in extract_text_from_pdf() when scanned PDFs are needed.
"""

from __future__ import annotations
import io
from typing import List, Dict


# ─────────────────────────────────────────────────────────────────────────────
# Public types
# ─────────────────────────────────────────────────────────────────────────────
PageDict  = Dict[str, object]   # {"page": int, "text": str}
ChunkDict = Dict[str, object]   # {"chunk": int, "text": str, "pages": str}


# ─────────────────────────────────────────────────────────────────────────────
def extract_text_from_pdf(uploaded_file) -> List[PageDict]:
    """
    Extract text from every page of an uploaded Streamlit PDF file.

    Parameters
    ----------
    uploaded_file : streamlit.runtime.uploaded_file_manager.UploadedFile
        The object returned by st.file_uploader().

    Returns
    -------
    List[PageDict]
        List of dicts, one per page: {"page": 1, "text": "..."}

    Raises
    ------
    ValueError
        If the PDF has no extractable text (likely a scanned document).
    RuntimeError
        If the file cannot be parsed as a PDF.
    """
    try:
        from pypdf import PdfReader
    except ImportError as exc:
        raise RuntimeError("pypdf is not installed. Run: pip install pypdf") from exc

    try:
        # Streamlit UploadedFile is file-like; wrap in BytesIO for PyPDF
        raw = uploaded_file.read()
        uploaded_file.seek(0)          # reset so the file can be re-read later
        reader = PdfReader(io.BytesIO(raw))
    except Exception as exc:
        raise RuntimeError(f"Could not open PDF: {exc}") from exc

    pages: List[PageDict] = []
    for i, page in enumerate(reader.pages, start=1):
        text = (page.extract_text() or "").strip()
        pages.append({"page": i, "text": text})

    # Detect scanned PDFs (all pages returned empty text)
    if all(not p["text"] for p in pages):
        raise ValueError(
            "No extractable text found. This PDF may be a scanned image. "
            "OCR support can be added in pdf_processor.py."
        )

    return pages


# ─────────────────────────────────────────────────────────────────────────────
def get_page_count(uploaded_file) -> int:
    """Return the total number of pages in the PDF without extracting text."""
    try:
        from pypdf import PdfReader
    except ImportError as exc:
        raise RuntimeError("pypdf is not installed.") from exc

    raw = uploaded_file.read()
    uploaded_file.seek(0)
    reader = PdfReader(io.BytesIO(raw))
    return len(reader.pages)


# ─────────────────────────────────────────────────────────────────────────────
def get_page_text(pages: List[PageDict], page_number: int) -> str:
    """
    Return the extracted text for a specific page (1-indexed).
    Returns an empty string if the page is not found.
    """
    for p in pages:
        if p["page"] == page_number:
            return p["text"]
    return ""


# ─────────────────────────────────────────────────────────────────────────────
def chunk_text(
    pages: List[PageDict],
    max_chars: int = 3000,
) -> List[ChunkDict]:
    """
    Split extracted pages into chunks suitable for sending to the AI model.

    Chunks respect paragraph boundaries where possible.  Each chunk carries
    a "pages" label (e.g. "1-3") so the UI can reference the source pages.

    Parameters
    ----------
    pages     : list of PageDict from extract_text_from_pdf()
    max_chars : maximum characters per chunk (default 3000)

    Returns
    -------
    List[ChunkDict]
        [{"chunk": 1, "text": "...", "pages": "1-2"}, ...]
    """
    chunks: List[ChunkDict] = []
    current_text   = ""
    current_pages: List[int] = []

    for page_dict in pages:
        page_num  = page_dict["page"]
        page_text = page_dict["text"]

        if not page_text:
            continue

        # If adding this page would exceed max_chars, flush current chunk first
        if current_text and len(current_text) + len(page_text) + 2 > max_chars:
            _flush(chunks, current_text, current_pages)
            current_text   = ""
            current_pages  = []

        current_text  += ("\n\n" if current_text else "") + page_text
        current_pages.append(page_num)

        # Hard-split if a single page is longer than max_chars
        while len(current_text) > max_chars:
            split_at = _find_split_point(current_text, max_chars)
            _flush(chunks, current_text[:split_at].strip(), current_pages)
            current_text  = current_text[split_at:].strip()
            # Keep the same page reference for the overflow portion

    # Flush remaining text
    if current_text.strip():
        _flush(chunks, current_text.strip(), current_pages)

    return chunks


# ─────────────────────────────────────────────────────────────────────────────
# Helpers
# ─────────────────────────────────────────────────────────────────────────────
def _flush(
    chunks: List[ChunkDict],
    text: str,
    page_nums: List[int],
) -> None:
    if not text:
        return
    page_label = (
        str(page_nums[0])
        if len(page_nums) == 1
        else f"{page_nums[0]}-{page_nums[-1]}"
    )
    chunks.append({
        "chunk": len(chunks) + 1,
        "text":  text,
        "pages": page_label,
    })


def _find_split_point(text: str, max_chars: int) -> int:
    """Find a good split point near max_chars (paragraph > sentence > word boundary)."""
    # Try paragraph boundary
    idx = text.rfind("\n\n", 0, max_chars)
    if idx > max_chars // 2:
        return idx + 2

    # Try sentence boundary
    for sep in (". ", "! ", "? "):
        idx = text.rfind(sep, 0, max_chars)
        if idx > max_chars // 2:
            return idx + len(sep)

    # Fall back to word boundary
    idx = text.rfind(" ", 0, max_chars)
    if idx > 0:
        return idx + 1

    return max_chars
