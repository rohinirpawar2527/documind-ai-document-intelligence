"""Entry point for the DocuMind Streamlit web application."""

import streamlit as st

from src.config import CONFIG
from src.pdf_processor import PDFExtractionResult, process_pdf_bytes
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


def render_upload_and_extraction_workspace() -> list[PDFExtractionResult]:
    """Render the PDF uploader and run in-memory extraction for uploaded files."""
    results: list[PDFExtractionResult] = []

    with st.container(border=True):
        st.subheader("PDF Upload & Text Extraction")
        st.markdown(
            '<p class="section-caption">'
            f"Upload one or more PDF files (max {CONFIG.max_upload_size_mb} MB each) "
            "to validate and extract page-level text in memory."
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
                "Upload one or more PDF documents above to inspect extraction status, "
                "page counts, character counts, and extracted text."
            )
            return results

        with st.spinner("Validating and extracting text from uploaded PDF(s)..."):
            for uploaded_file in uploaded_files:
                file_bytes = uploaded_file.getvalue()
                result = process_pdf_bytes(
                    filename=uploaded_file.name,
                    file_bytes=file_bytes,
                )
                results.append(result)

        render_extraction_results(results)

    return results


def main() -> None:
    """Render the DocuMind Phase 2 dashboard."""
    configure_page()
    inject_custom_styles()
    render_sidebar()
    render_hero_banner()

    metrics_placeholder = st.empty()
    st.markdown("")
    left_col, right_col = st.columns([1.6, 0.9], gap="large")

    with left_col:
        results = render_upload_and_extraction_workspace()
    with right_col:
        render_roadmap_panel()

    with metrics_placeholder.container():
        render_overview_metrics(results)


if __name__ == "__main__":
    main()
