"""Automated unit tests for DocuMind intelligent text chunking."""

import pytest

from src.pdf_processor import PDFExtractionResult, PageContent
from src.text_chunker import (
    chunk_extraction_result,
    chunk_pages,
    chunk_text,
    estimate_token_count,
    validate_chunk_params,
)


def test_empty_text_and_empty_documents_return_no_chunks() -> None:
    assert chunk_text("") == []
    assert chunk_text("   \n\n\t  ") == []

    empty_pages = [
        PageContent(page_number=1, text="", char_count=0, is_empty=True),
        PageContent(page_number=2, text="   ", char_count=0, is_empty=True),
    ]
    assert chunk_pages(empty_pages, filename="blank.pdf") == []

    failed_result = PDFExtractionResult(
        filename="scanned.pdf",
        file_size_bytes=1024,
        status="ocr_required",
        message="OCR required",
        page_count=1,
    )
    assert chunk_extraction_result(failed_result) == []


def test_short_text_produces_single_chunk_with_metadata() -> None:
    sample = "DocuMind extracts structured insights from uploaded PDF documents."
    chunks = chunk_text(sample, filename="overview.pdf", page_number=3)

    assert len(chunks) == 1
    chunk = chunks[0]
    assert chunk.chunk_index == 0
    assert chunk.chunk_id == "overview_chunk_0000"
    assert chunk.filename == "overview.pdf"
    assert chunk.page_number == 3
    assert chunk.page_end == 3
    assert chunk.page_range == "3"
    assert chunk.page_numbers == (3,)
    assert chunk.text == sample
    assert chunk.char_count == len(sample)
    assert chunk.token_count == estimate_token_count(sample)


def test_validation_rejects_invalid_chunk_size_and_overlap() -> None:
    with pytest.raises(ValueError, match="chunk_size"):
        validate_chunk_params(0, 0)

    with pytest.raises(ValueError, match="chunk_size"):
        validate_chunk_params(-100, 0)

    with pytest.raises(ValueError, match="chunk_size"):
        validate_chunk_params(True, 0)

    with pytest.raises(ValueError, match="chunk_overlap"):
        validate_chunk_params(500, -1)

    with pytest.raises(ValueError, match="strictly less"):
        validate_chunk_params(100, 100)

    with pytest.raises(ValueError, match="strictly less"):
        validate_chunk_params(100, 150)

    with pytest.raises(ValueError, match="strictly less"):
        chunk_text("Some text", chunk_size=50, chunk_overlap=50)


def test_long_text_chunking_preserves_all_sentences_and_respects_boundaries() -> None:
    sentences = [f"Sentence number {i} explains document chunking clearly." for i in range(1, 61)]
    paragraphs = [
        " ".join(sentences[i : i + 10])
        for i in range(0, len(sentences), 10)
    ]
    document_text = "\n\n".join(paragraphs)

    chunks = chunk_text(
        document_text,
        filename="long_report.pdf",
        chunk_size=120,
        chunk_overlap=30,
    )

    assert len(chunks) > 1
    for expected_idx, chunk in enumerate(chunks):
        assert chunk.chunk_index == expected_idx
        assert chunk.chunk_id == f"long_report_chunk_{expected_idx:04d}"
        assert chunk.filename == "long_report.pdf"
        assert chunk.token_count <= 120
        # Boundary preference: each chunk should end at sentence punctuation.
        assert chunk.text.endswith(".")

    # Verify zero meaningful text loss: every sentence appears in at least one chunk.
    combined_chunks = "\n".join(c.text for c in chunks)
    for sentence in sentences:
        assert sentence in combined_chunks


def test_default_500_token_chunk_size_and_100_token_overlap() -> None:
    sentences = [
        f"Record {i} provides verifiable context for retrieval augmented generation."
        for i in range(1, 141)
    ]
    document_text = "\n\n".join(
        " ".join(sentences[i : i + 20]) for i in range(0, len(sentences), 20)
    )

    chunks = chunk_text(document_text, filename="manual.pdf")

    assert len(chunks) >= 3
    for chunk in chunks:
        assert chunk.token_count <= 500
    # Verify overlap: the beginning of chunk 1 should share content from the end of chunk 0.
    chunk0_sentences = {s.strip() for s in chunks[0].text.split(".") if s.strip()}
    chunk1_sentences = {s.strip() for s in chunks[1].text.split(".") if s.strip()}
    assert len(chunk0_sentences & chunk1_sentences) > 0


def test_zero_overlap_produces_disjoint_chunks() -> None:
    sentences = [f"UniqueMarker_{i} ends cleanly." for i in range(1, 25)]
    text = " ".join(sentences)

    chunks = chunk_text(text, filename="disjoint.pdf", chunk_size=25, chunk_overlap=0)
    assert len(chunks) > 1

    seen_markers: list[str] = []
    for chunk in chunks:
        markers = [word for word in chunk.text.split() if word.startswith("UniqueMarker_")]
        seen_markers.extend(markers)

    # With 0 overlap, no marker is repeated across chunks and none are lost.
    assert len(seen_markers) == len(set(seen_markers)) == len(sentences)


def test_multipage_extraction_result_preserves_page_ranges_and_skips_empty_pages() -> None:
    page1 = "Page one discusses system architecture. Page one also defines ingestion."
    page2 = ""  # Empty page in the middle
    page3 = "Page three covers vector indexing. Page three concludes the specification."

    extraction_result = PDFExtractionResult(
        filename="architecture_spec.pdf",
        file_size_bytes=4096,
        status="success",
        message="Extracted successfully",
        page_count=3,
        non_empty_page_count=2,
        empty_page_numbers=[2],
        total_char_count=len(page1) + len(page3),
        pages=[
            PageContent(page_number=1, text=page1, char_count=len(page1), is_empty=False),
            PageContent(page_number=2, text=page2, char_count=0, is_empty=True),
            PageContent(page_number=3, text=page3, char_count=len(page3), is_empty=False),
        ],
    )

    # Chunk size big enough to span page 1 -> page 3 in one chunk, and small enough to split.
    merged_chunks = chunk_extraction_result(
        extraction_result,
        chunk_size=100,
        chunk_overlap=10,
    )
    assert len(merged_chunks) == 1
    assert merged_chunks[0].page_number == 1
    assert merged_chunks[0].page_end == 3
    assert merged_chunks[0].page_range == "1-3"
    assert merged_chunks[0].page_numbers == (1, 3)

    split_chunks = chunk_extraction_result(
        extraction_result,
        chunk_size=12,
        chunk_overlap=3,
    )
    assert len(split_chunks) >= 2
    assert split_chunks[0].page_number == 1
    assert split_chunks[-1].page_end == 3
    combined = " ".join(c.text for c in split_chunks)
    assert "system architecture" in combined
    assert "concludes the specification" in combined


def test_unbroken_long_token_splits_without_losing_characters() -> None:
    long_token = "A" * 120
    chunks = chunk_text(long_token, filename="token.pdf", chunk_size=10, chunk_overlap=0)

    assert len(chunks) >= 2
    reconstructed = "".join(c.text for c in chunks)
    assert reconstructed == long_token
