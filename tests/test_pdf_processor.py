"""Automated unit tests for DocuMind PDF validation and text extraction."""

import pymupdf

from src.pdf_processor import process_pdf_bytes, validate_pdf_input


def _build_pdf_bytes(page_texts: list[str]) -> bytes:
    """Create an in-memory PDF document with one page per entry in page_texts."""
    doc = pymupdf.open()
    try:
        for text in page_texts:
            page = doc.new_page()
            if text:
                page.insert_text((72, 72), text)
        return doc.tobytes()
    finally:
        doc.close()


def _build_encrypted_pdf_bytes(text: str, user_pw: str = "secret") -> bytes:
    """Create an in-memory password-protected PDF document."""
    doc = pymupdf.open()
    try:
        page = doc.new_page()
        page.insert_text((72, 72), text)
        return doc.tobytes(
            encryption=pymupdf.PDF_ENCRYPT_AES_256,
            user_pw=user_pw,
            owner_pw="owner_secret",
        )
    finally:
        doc.close()


def test_valid_single_page_pdf() -> None:
    pdf_bytes = _build_pdf_bytes(["DocuMind Phase 2 PDF extraction test."])
    result = process_pdf_bytes("sample.pdf", pdf_bytes)

    assert result.status == "success"
    assert result.is_success is True
    assert result.page_count == 1
    assert result.non_empty_page_count == 1
    assert result.empty_page_numbers == []
    assert result.pages[0].page_number == 1
    assert "DocuMind Phase 2 PDF extraction test." in result.pages[0].text
    assert result.total_char_count == result.pages[0].char_count
    assert result.total_char_count > 0


def test_valid_multipage_pdf_preserves_page_numbers() -> None:
    pdf_bytes = _build_pdf_bytes(
        [
            "First page content",
            "Second page content",
            "Third page content",
        ]
    )
    result = process_pdf_bytes("multi.pdf", pdf_bytes)

    assert result.status == "success"
    assert result.page_count == 3
    assert [p.page_number for p in result.pages] == [1, 2, 3]
    assert "First page content" in result.pages[0].text
    assert "Second page content" in result.pages[1].text
    assert "Third page content" in result.pages[2].text
    assert "--- Page 1 ---" in result.full_text
    assert "--- Page 2 ---" in result.full_text
    assert "--- Page 3 ---" in result.full_text
    assert result.total_char_count == sum(p.char_count for p in result.pages)


def test_pdf_with_empty_text_pages() -> None:
    pdf_bytes = _build_pdf_bytes(
        [
            "Introduction text on page one.",
            "",
            "Conclusion text on page three.",
        ]
    )
    result = process_pdf_bytes("mixed_empty_pages.pdf", pdf_bytes)

    assert result.status == "success"
    assert result.page_count == 3
    assert result.non_empty_page_count == 2
    assert result.empty_page_numbers == [2]
    assert result.pages[1].is_empty is True
    assert result.pages[1].char_count == 0
    assert "[No extractable text on this page]" in result.full_text


def test_scanned_pdf_without_extractable_text_requires_ocr() -> None:
    # Draw vector graphics with no text layer to simulate a scanned/image-only PDF.
    doc = pymupdf.open()
    try:
        for _ in range(2):
            page = doc.new_page()
            page.draw_rect(pymupdf.Rect(50, 50, 200, 200), color=(0, 0, 0))
        scanned_bytes = doc.tobytes()
    finally:
        doc.close()

    result = process_pdf_bytes("scanned.pdf", scanned_bytes)

    assert result.status == "ocr_required"
    assert result.is_success is False
    assert result.page_count == 2
    assert result.total_char_count == 0
    assert "ocr" in result.message.lower()
    assert "not yet supported" in result.message.lower()


def test_empty_zero_byte_pdf() -> None:
    result = process_pdf_bytes("empty.pdf", b"")

    assert result.status == "error"
    assert result.is_success is False
    assert result.page_count == 0
    assert "empty" in result.message.lower()


def test_corrupted_pdf_with_invalid_header() -> None:
    result = process_pdf_bytes("bad_header.pdf", b"this is not a pdf file")

    assert result.status == "error"
    assert result.is_success is False
    assert "valid pdf" in result.message.lower()


def test_corrupted_pdf_with_pdf_header_and_broken_body() -> None:
    corrupted_bytes = b"%PDF-1.7\n%corrupted-stream-without-xref-or-objects"
    result = process_pdf_bytes("corrupted.pdf", corrupted_bytes)

    assert result.status == "error"
    assert result.is_success is False
    assert "corrupted" in result.message.lower() or "failed to read" in result.message.lower()


def test_password_protected_pdf() -> None:
    encrypted_bytes = _build_encrypted_pdf_bytes("Confidential content", user_pw="pass123")
    result = process_pdf_bytes("protected.pdf", encrypted_bytes)

    assert result.status == "error"
    assert result.is_success is False
    assert "password-protected" in result.message.lower()


def test_invalid_file_extension_rejected() -> None:
    error = validate_pdf_input("notes.txt", b"%PDF-1.4 sample")
    assert error is not None
    assert ".pdf" in error.lower()


def test_oversized_pdf_rejected() -> None:
    pdf_bytes = _build_pdf_bytes(["Some text"])
    result = process_pdf_bytes("large.pdf", pdf_bytes, max_size_bytes=50)

    assert result.status == "error"
    assert result.is_success is False
    assert "exceeds" in result.message.lower()
