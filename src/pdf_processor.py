"""PDF validation and page-by-page text extraction using PyMuPDF."""

from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

import pymupdf

from src.config import CONFIG

PDF_MAGIC_HEADER = b"%PDF-"
DEFAULT_MAX_FILE_SIZE_BYTES = CONFIG.max_upload_size_mb * 1024 * 1024


@dataclass(frozen=True)
class PageContent:
    """Extracted text and metadata for a single PDF page."""

    page_number: int
    text: str
    char_count: int
    is_empty: bool


@dataclass(frozen=True)
class PDFExtractionResult:
    """Structured result of validating and extracting text from a PDF document."""

    filename: str
    file_size_bytes: int
    status: str  # "success" | "ocr_required" | "error"
    message: str
    page_count: int = 0
    non_empty_page_count: int = 0
    empty_page_numbers: list[int] = field(default_factory=list)
    total_char_count: int = 0
    pages: list[PageContent] = field(default_factory=list)

    @property
    def is_success(self) -> bool:
        """Return True only when extractable text was obtained from the PDF."""
        return self.status == "success"

    @property
    def full_text(self) -> str:
        """Return combined text across all pages with explicit page markers."""
        sections: list[str] = []
        for page in self.pages:
            body = page.text if not page.is_empty else "[No extractable text on this page]"
            sections.append(f"--- Page {page.page_number} ---\n{body}")
        return "\n\n".join(sections)


def validate_pdf_input(
    filename: str,
    file_bytes: bytes,
    max_size_bytes: int = DEFAULT_MAX_FILE_SIZE_BYTES,
) -> Optional[str]:
    """Validate file name, extension, size, and PDF header before parsing.

    Returns an error message string if validation fails, or None if valid.
    """
    if not filename or not filename.strip():
        return "Uploaded file must have a valid filename."

    if Path(filename).suffix.lower() != ".pdf":
        return f"Unsupported file extension for '{filename}'. Only .pdf files are allowed."

    if file_bytes is None or len(file_bytes) == 0:
        return f"'{filename}' is empty (0 bytes) and cannot be processed."

    if len(file_bytes) > max_size_bytes:
        max_mb = max_size_bytes / (1024 * 1024)
        actual_mb = len(file_bytes) / (1024 * 1024)
        return (
            f"'{filename}' is {actual_mb:.2f} MB, which exceeds the maximum "
            f"allowed file size of {max_mb:.0f} MB."
        )

    # Allow leading whitespace or UTF-8 BOM before the %PDF- header.
    header_probe = file_bytes[:1024].lstrip(b"\xef\xbb\xbf \t\r\n")
    if not header_probe.startswith(PDF_MAGIC_HEADER):
        return f"'{filename}' does not appear to be a valid PDF file (missing %PDF header)."

    return None


def _extract_pages(doc: pymupdf.Document) -> tuple[list[PageContent], list[int], int]:
    """Extract normalized text page-by-page while preserving 1-based page numbers."""
    pages: list[PageContent] = []
    empty_page_numbers: list[int] = []
    total_chars = 0

    for page_index in range(doc.page_count):
        page_number = page_index + 1
        raw_text = doc.load_page(page_index).get_text("text") or ""
        cleaned_text = raw_text.strip()
        is_empty = len(cleaned_text) == 0
        char_count = len(cleaned_text)

        if is_empty:
            empty_page_numbers.append(page_number)
        else:
            total_chars += char_count

        pages.append(
            PageContent(
                page_number=page_number,
                text=cleaned_text,
                char_count=char_count,
                is_empty=is_empty,
            )
        )

    return pages, empty_page_numbers, total_chars


def process_pdf_bytes(
    filename: str,
    file_bytes: bytes,
    max_size_bytes: int = DEFAULT_MAX_FILE_SIZE_BYTES,
) -> PDFExtractionResult:
    """Validate an in-memory PDF byte stream and extract text page by page.

    Private uploaded documents are processed strictly in memory and never
    persisted to disk.
    """
    file_size = len(file_bytes) if file_bytes is not None else 0
    validation_error = validate_pdf_input(
        filename=filename,
        file_bytes=file_bytes,
        max_size_bytes=max_size_bytes,
    )
    if validation_error is not None:
        return PDFExtractionResult(
            filename=filename,
            file_size_bytes=file_size,
            status="error",
            message=validation_error,
        )

    doc: Optional[pymupdf.Document] = None
    try:
        doc = pymupdf.open(stream=file_bytes, filetype="pdf")

        if doc.needs_pass:
            return PDFExtractionResult(
                filename=filename,
                file_size_bytes=file_size,
                status="error",
                message=(
                    f"'{filename}' is password-protected. Please remove the password "
                    "protection before uploading."
                ),
            )

        page_count = doc.page_count
        if page_count == 0:
            return PDFExtractionResult(
                filename=filename,
                file_size_bytes=file_size,
                status="error",
                message=f"'{filename}' contains 0 pages.",
            )

        pages, empty_page_numbers, total_chars = _extract_pages(doc)
        non_empty_count = page_count - len(empty_page_numbers)

        # Detect scanned / image-only PDFs that contain pages but zero extractable text.
        if total_chars == 0:
            return PDFExtractionResult(
                filename=filename,
                file_size_bytes=file_size,
                status="ocr_required",
                message=(
                    f"No extractable text was found in '{filename}' ({page_count} page(s)). "
                    "It appears to be a scanned or image-based PDF, and OCR is not yet "
                    "supported in Phase 2."
                ),
                page_count=page_count,
                non_empty_page_count=0,
                empty_page_numbers=empty_page_numbers,
                total_char_count=0,
                pages=pages,
            )

        empty_note = (
            f" ({len(empty_page_numbers)} empty page(s) had no extractable text)"
            if empty_page_numbers
            else ""
        )
        return PDFExtractionResult(
            filename=filename,
            file_size_bytes=file_size,
            status="success",
            message=(
                f"Extracted {total_chars:,} characters across "
                f"{non_empty_count}/{page_count} page(s){empty_note}."
            ),
            page_count=page_count,
            non_empty_page_count=non_empty_count,
            empty_page_numbers=empty_page_numbers,
            total_char_count=total_chars,
            pages=pages,
        )

    except (pymupdf.FileDataError, RuntimeError, ValueError) as exc:
        return PDFExtractionResult(
            filename=filename,
            file_size_bytes=file_size,
            status="error",
            message=f"Failed to read '{filename}': the PDF may be corrupted ({exc}).",
        )
    except Exception as exc:  # Defensive boundary so UI never crashes on malformed input.
        return PDFExtractionResult(
            filename=filename,
            file_size_bytes=file_size,
            status="error",
            message=f"Unexpected error while processing '{filename}': {exc}",
        )
    finally:
        if doc is not None:
            doc.close()
