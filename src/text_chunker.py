"""Boundary-aware, metadata-preserving text chunking for DocuMind."""

from dataclasses import dataclass
from pathlib import Path
import re
from typing import Sequence

from src.config import CONFIG
from src.pdf_processor import PDFExtractionResult, PageContent

_TOKEN_PATTERN = re.compile(r"\w+|[^\w\s]", re.UNICODE)
_PARAGRAPH_SPLIT_PATTERN = re.compile(r"\n\s*\n+")
_SENTENCE_SPLIT_PATTERN = re.compile(r"(?<=[.!?])\s+(?=[\"'(\[\w])")


@dataclass(frozen=True)
class TextChunk:
    """A single text chunk paired with source document and page metadata."""

    chunk_id: str
    chunk_index: int
    filename: str
    page_number: int
    page_end: int
    page_range: str
    page_numbers: tuple[int, ...]
    text: str
    token_count: int
    char_count: int


@dataclass(frozen=True)
class _AtomicSegment:
    """Internal indivisible unit of text tied to a specific source page."""

    text: str
    page_number: int
    token_count: int
    join_with: str  # Separator before this segment when joining ("", " ", "\n", "\n\n")


def estimate_token_count(text: str) -> int:
    """Estimate token count deterministically using word and punctuation units.

    Each standard word (<= 16 characters) or punctuation symbol counts as one
    token; abnormally long unbroken tokens (such as URLs or hashes) scale at
    ~4 characters per subword token.
    """
    if not text or not text.strip():
        return 0
    return sum(
        1 if len(token) <= 16 else (len(token) + 3) // 4
        for token in _TOKEN_PATTERN.findall(text)
    )


def validate_chunk_params(chunk_size: int, chunk_overlap: int) -> None:
    """Validate chunk_size and chunk_overlap parameters.

    Raises:
        ValueError: If chunk_size is not a positive integer, chunk_overlap is
            negative, or chunk_overlap >= chunk_size.
    """
    if isinstance(chunk_size, bool) or not isinstance(chunk_size, int) or chunk_size <= 0:
        raise ValueError("chunk_size must be a positive integer greater than 0.")

    if isinstance(chunk_overlap, bool) or not isinstance(chunk_overlap, int) or chunk_overlap < 0:
        raise ValueError("chunk_overlap must be an integer greater than or equal to 0.")

    if chunk_overlap >= chunk_size:
        raise ValueError(
            f"chunk_overlap ({chunk_overlap}) must be strictly less than "
            f"chunk_size ({chunk_size})."
        )


def _split_oversized_unit(text: str, max_tokens: int) -> list[tuple[str, str]]:
    """Split a unit exceeding max_tokens by lines, words, then characters.

    Returns a list of (piece_text, join_separator) pairs without dropping text.
    """
    # Step 1: try line boundaries
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    if len(lines) > 1:
        pieces: list[tuple[str, str]] = []
        for idx, line in enumerate(lines):
            sep = "\n" if idx > 0 else " "
            if estimate_token_count(line) <= max_tokens:
                pieces.append((line, sep))
            else:
                sub_pieces = _split_by_words_or_chars(line, max_tokens)
                for sub_idx, (sub_text, sub_sep) in enumerate(sub_pieces):
                    pieces.append((sub_text, sep if sub_idx == 0 else sub_sep))
        return pieces

    return _split_by_words_or_chars(text, max_tokens)


def _split_by_words_or_chars(text: str, max_tokens: int) -> list[tuple[str, str]]:
    """Split text at whitespace boundaries, falling back to character slices."""
    words = text.split()
    if len(words) > 1:
        pieces: list[tuple[str, str]] = []
        for word in words:
            if estimate_token_count(word) <= max_tokens:
                pieces.append((word, " "))
            else:
                pieces.extend(_split_long_token_by_chars(word, max_tokens))
        return pieces

    return _split_long_token_by_chars(text.strip(), max_tokens)


def _split_long_token_by_chars(token_text: str, max_tokens: int) -> list[tuple[str, str]]:
    """Split an indivisible long token into character slices so no text is lost."""
    if not token_text:
        return []
    # Keep each character slice bounded so it cannot exceed max_tokens even if punctuation-heavy.
    slice_width = max(1, max_tokens * 4)
    if estimate_token_count(token_text) <= max_tokens:
        return [(token_text, " ")]

    pieces: list[tuple[str, str]] = []
    start = 0
    while start < len(token_text):
        end = min(len(token_text), start + slice_width)
        candidate = token_text[start:end]
        # Shrink slice if punctuation density pushes token estimate above max_tokens.
        while len(candidate) > 1 and estimate_token_count(candidate) > max_tokens:
            end -= 1
            candidate = token_text[start:end]
        pieces.append((candidate, "" if start > 0 else " "))
        start = end
    return pieces


def _decompose_page(page: PageContent, chunk_size: int) -> list[_AtomicSegment]:
    """Break a single page's text into ordered paragraph/sentence-aware segments."""
    if page.is_empty or not page.text.strip():
        return []

    segments: list[_AtomicSegment] = []
    paragraphs = [
        para.strip()
        for para in _PARAGRAPH_SPLIT_PATTERN.split(page.text.strip())
        if para.strip()
    ]

    for para_idx, paragraph in enumerate(paragraphs):
        sentences = [
            sent.strip()
            for sent in _SENTENCE_SPLIT_PATTERN.split(paragraph)
            if sent.strip()
        ]
        if not sentences:
            continue

        for sent_idx, sentence in enumerate(sentences):
            is_para_start = sent_idx == 0
            # Separate paragraphs with a blank line; separate sentences with a space.
            default_sep = "\n\n" if (is_para_start and (para_idx > 0 or segments)) else " "

            token_count = estimate_token_count(sentence)
            if token_count <= chunk_size:
                segments.append(
                    _AtomicSegment(
                        text=sentence,
                        page_number=page.page_number,
                        token_count=max(1, token_count),
                        join_with=default_sep,
                    )
                )
            else:
                sub_pieces = _split_oversized_unit(sentence, chunk_size)
                for piece_idx, (piece_text, piece_sep) in enumerate(sub_pieces):
                    piece_tokens = max(1, estimate_token_count(piece_text))
                    segments.append(
                        _AtomicSegment(
                            text=piece_text,
                            page_number=page.page_number,
                            token_count=piece_tokens,
                            join_with=default_sep if piece_idx == 0 else piece_sep,
                        )
                    )

    return segments


def _join_segments(segments: Sequence[_AtomicSegment]) -> str:
    """Reconstruct readable text from segments while preserving paragraph breaks."""
    if not segments:
        return ""

    parts: list[str] = [segments[0].text]
    for seg in segments[1:]:
        parts.append(seg.join_with)
        parts.append(seg.text)
    return "".join(parts).strip()


def _format_chunk_id(filename: str, chunk_index: int) -> str:
    """Create a deterministic, readable chunk identifier."""
    stem = Path(filename).stem or "document"
    normalized_stem = re.sub(r"[^A-Za-z0-9_-]+", "_", stem).strip("_") or "document"
    return f"{normalized_stem}_chunk_{chunk_index:04d}"


def _format_page_range(page_numbers: Sequence[int]) -> tuple[int, int, str, tuple[int, ...]]:
    """Compute unique sorted page metadata for a chunk's segments."""
    unique_pages = tuple(sorted(set(page_numbers)))
    start_page = unique_pages[0]
    end_page = unique_pages[-1]
    page_range = str(start_page) if start_page == end_page else f"{start_page}-{end_page}"
    return start_page, end_page, page_range, unique_pages


def chunk_pages(
    pages: Sequence[PageContent],
    filename: str = "document.pdf",
    chunk_size: int = CONFIG.default_chunk_size,
    chunk_overlap: int = CONFIG.default_chunk_overlap,
) -> list[TextChunk]:
    """Split extracted PDF pages into overlapping, boundary-aware TextChunk objects.

    Args:
        pages: Ordered sequence of PageContent objects from PDF extraction.
        filename: Source document filename stored in chunk metadata.
        chunk_size: Target maximum tokens per chunk (default: 500).
        chunk_overlap: Target overlapping tokens carried into the next chunk (default: 100).

    Returns:
        Ordered list of TextChunk instances with full source metadata.
    """
    validate_chunk_params(chunk_size, chunk_overlap)

    if not filename or not filename.strip():
        raise ValueError("filename must be a non-empty string.")

    all_segments: list[_AtomicSegment] = []
    for page in pages:
        page_segments = _decompose_page(page, chunk_size)
        if page_segments and all_segments:
            # Mark page transitions with a paragraph break for readability.
            first = page_segments[0]
            page_segments[0] = _AtomicSegment(
                text=first.text,
                page_number=first.page_number,
                token_count=first.token_count,
                join_with="\n\n",
            )
        all_segments.extend(page_segments)

    if not all_segments:
        return []

    chunks: list[TextChunk] = []
    start_idx = 0
    total_segments = len(all_segments)

    while start_idx < total_segments:
        current_tokens = 0
        end_idx = start_idx

        # Pack segments up to chunk_size, always taking at least one segment.
        while end_idx < total_segments:
            seg_tokens = all_segments[end_idx].token_count
            if end_idx > start_idx and current_tokens + seg_tokens > chunk_size:
                break
            current_tokens += seg_tokens
            end_idx += 1

        chunk_segments = all_segments[start_idx:end_idx]
        chunk_body = _join_segments(chunk_segments)
        page_start, page_end, page_range, unique_pages = _format_page_range(
            [seg.page_number for seg in chunk_segments]
        )

        chunk_index = len(chunks)
        chunks.append(
            TextChunk(
                chunk_id=_format_chunk_id(filename, chunk_index),
                chunk_index=chunk_index,
                filename=filename,
                page_number=page_start,
                page_end=page_end,
                page_range=page_range,
                page_numbers=unique_pages,
                text=chunk_body,
                token_count=estimate_token_count(chunk_body),
                char_count=len(chunk_body),
            )
        )

        if end_idx >= total_segments:
            break

        # Step backward from end_idx to carry up to chunk_overlap tokens into the next chunk.
        if chunk_overlap == 0:
            start_idx = end_idx
        else:
            overlap_tokens = 0
            next_start = end_idx
            while next_start > start_idx + 1:
                candidate_tokens = all_segments[next_start - 1].token_count
                if overlap_tokens + candidate_tokens > chunk_overlap:
                    break
                overlap_tokens += candidate_tokens
                next_start -= 1
            start_idx = next_start

    return chunks


def chunk_text(
    text: str,
    filename: str = "document.pdf",
    page_number: int = 1,
    chunk_size: int = CONFIG.default_chunk_size,
    chunk_overlap: int = CONFIG.default_chunk_overlap,
) -> list[TextChunk]:
    """Chunk raw text for a single page or standalone string."""
    validate_chunk_params(chunk_size, chunk_overlap)
    cleaned = (text or "").strip()
    if not cleaned:
        return []

    page = PageContent(
        page_number=page_number,
        text=cleaned,
        char_count=len(cleaned),
        is_empty=False,
    )
    return chunk_pages(
        pages=[page],
        filename=filename,
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
    )


def chunk_extraction_result(
    result: PDFExtractionResult,
    chunk_size: int = CONFIG.default_chunk_size,
    chunk_overlap: int = CONFIG.default_chunk_overlap,
) -> list[TextChunk]:
    """Chunk all extracted pages of a successful PDFExtractionResult."""
    validate_chunk_params(chunk_size, chunk_overlap)
    if not result.is_success or not result.pages:
        return []

    return chunk_pages(
        pages=result.pages,
        filename=result.filename,
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
    )
