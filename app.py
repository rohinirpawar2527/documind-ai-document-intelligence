"""Entry point for the DocuMind Streamlit web application."""

import streamlit as st

from src.config import CONFIG
from src.pdf_processor import PDFExtractionResult, process_pdf_bytes
from src.text_chunker import TextChunk, chunk_extraction_result
from src.ui import (
    inject_custom_styles,
    render_extraction_results,
    render_hero_banner,
    render_overview_metrics,
    render_roadmap_panel,
    render_sidebar,
)


def configure_page() -> None:
    """Configure Streamlit page metadata and layout."""
    st.set_page_config(
        page_title=f"{CONFIG.app_name} | {CONFIG.app_tagline}",
        page_icon="📄",
        layout="wide",
        initial_sidebar_state="expanded",
    )


def render_upload_and_chunking_workspace(
    chunk_size: int,
    chunk_overlap: int,
) -> tuple[list[PDFExtractionResult], dict[int, list[TextChunk]]]:
    """Render the PDF uploader, run extraction, and generate text chunks."""
    results: list[PDFExtractionResult] = []
    chunks_by_doc: dict[int, list[TextChunk]] = {}

    with st.container(border=True):
        st.subheader("PDF Upload, Extraction & Chunking")
        st.markdown(
            '<p class="section-caption">'
            f"Upload PDF files (max {CONFIG.max_upload_size_mb} MB each) to extract "
            f"page-numbered text and split it into ~{chunk_size}-token chunks "
            f"with {chunk_overlap}-token overlap."
            "</p>",
            unsafe_allow_html=True,
        )

        uploaded_files = st.file_uploader(
            label="Upload PDF documents",
            type=["pdf"],
            accept_multiple_files=True,
            help=(
                f"Only .pdf files up to {CONFIG.max_upload_size_mb} MB are supported. "
                "Files are processed in memory and are not saved permanently."
            ),
        )

        if not uploaded_files:
            st.info(
                "Upload one or more PDF documents above to extract text and inspect "
                "generated chunks with page metadata. Adjust chunk size and overlap "
                "from the sidebar."
            )
            return results, chunks_by_doc

        with st.spinner("Extracting text and generating chunks..."):
            for idx, uploaded_file in enumerate(uploaded_files):
                file_bytes = uploaded_file.getvalue()
                result = process_pdf_bytes(
                    filename=uploaded_file.name,
                    file_bytes=file_bytes,
                )
                results.append(result)
                if result.is_success:
                    chunks_by_doc[idx] = chunk_extraction_result(
                        result=result,
                        chunk_size=chunk_size,
                        chunk_overlap=chunk_overlap,
                    )
                else:
                    chunks_by_doc[idx] = []

        render_extraction_results(results, chunks_by_doc)

    return results, chunks_by_doc


def main() -> None:
    """Render the DocuMind Phase 3 dashboard."""
    configure_page()
    inject_custom_styles()
    chunk_size, chunk_overlap = render_sidebar()
    render_hero_banner()

    metrics_placeholder = st.empty()
    st.markdown("")
    left_col, right_col = st.columns([1.65, 0.85], gap="large")

    with left_col:
        results, chunks_by_doc = render_upload_and_chunking_workspace(
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
        )
    with right_col:
        render_roadmap_panel()

    with metrics_placeholder.container():
        render_overview_metrics(results, chunks_by_doc)


if __name__ == "__main__":
    main()
