"""Reusable Streamlit UI components for the DocuMind PDF extraction dashboard."""

from typing import Sequence
import streamlit as st

from src.config import CONFIG
from src.pdf_processor import PDFExtractionResult


def format_file_size(num_bytes: int) -> str:
    """Format a byte count into a human-readable KB or MB string."""
    if num_bytes < 1024:
        return f"{num_bytes} B"
    size_kb = num_bytes / 1024
    if size_kb < 1024:
        return f"{size_kb:.2f} KB"
    return f"{size_kb / 1024:.2f} MB"


def inject_custom_styles() -> None:
    """Apply lightweight CSS styling for a modern dashboard look."""
    st.markdown(
        """
        <style>
            .block-container {
                padding-top: 2rem;
                padding-bottom: 2.5rem;
                max-width: 1200px;
            }
            .documind-hero {
                background: linear-gradient(135deg, #0f172a 0%, #1e293b 65%, #0f766e 100%);
                color: #f8fafc;
                padding: 2rem 2.25rem;
                border-radius: 16px;
                margin-bottom: 1.5rem;
                border: 1px solid rgba(148, 163, 184, 0.2);
                box-shadow: 0 10px 25px rgba(15, 23, 42, 0.14);
            }
            .documind-badge {
                display: inline-block;
                background: rgba(20, 184, 166, 0.2);
                color: #5eead4;
                border: 1px solid rgba(94, 234, 212, 0.35);
                font-size: 0.78rem;
                font-weight: 600;
                letter-spacing: 0.04em;
                padding: 0.25rem 0.65rem;
                border-radius: 999px;
                margin-bottom: 0.75rem;
                text-transform: uppercase;
            }
            .documind-hero h1 {
                margin: 0 0 0.4rem 0;
                font-size: 2.15rem;
                font-weight: 700;
                letter-spacing: -0.02em;
                color: #ffffff;
            }
            .documind-hero p {
                margin: 0;
                font-size: 1.02rem;
                line-height: 1.6;
                color: #cbd5e1;
                max-width: 820px;
            }
            .section-caption {
                color: #64748b;
                font-size: 0.9rem;
                margin-top: -0.35rem;
                margin-bottom: 1rem;
            }
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_sidebar() -> None:
    """Render sidebar branding, active Phase 2 capabilities, and privacy notice."""
    with st.sidebar:
        st.markdown(f"### 📄 {CONFIG.app_name}")
        st.caption(CONFIG.app_tagline)
        st.divider()

        st.markdown("#### Platform Status")
        st.info(f"**Current Milestone:**\n{CONFIG.phase_label}")

        st.markdown("#### Active Module")
        st.markdown(
            "- **Upload Validation:** Extension, size, PDF header\n"
            "- **Text Extraction:** PyMuPDF (`fitz`) page-by-page\n"
            "- **Max File Size:** "
            f"{CONFIG.max_upload_size_mb} MB per PDF"
        )

        st.markdown("#### Upcoming Modules")
        st.markdown(
            "- **Embeddings & FAISS:** Planned\n"
            "- **Grounded RAG Q&A:** Planned\n"
            "- **Summarization:** Planned"
        )

        st.divider()
        st.markdown("#### Privacy & Storage")
        st.caption(
            "Uploaded PDFs are processed strictly in memory and are never "
            "stored permanently on disk."
        )
        st.caption(f"Environment: `{CONFIG.app_env}`")


def render_hero_banner() -> None:
    """Render the main DocuMind branding and project overview header."""
    st.markdown(
        f"""
        <div class="documind-hero">
            <span class="documind-badge">{CONFIG.phase_label}</span>
            <h1>{CONFIG.app_name}</h1>
            <p>
                <strong>{CONFIG.app_tagline}</strong> — Upload one or more PDF documents,
                validate their structure, extract page-numbered text with PyMuPDF, and
                inspect document readiness before downstream RAG indexing.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_overview_metrics(results: Sequence[PDFExtractionResult]) -> None:
    """Render top-level metrics summarizing uploaded and extracted documents."""
    total_files = len(results)
    successful_files = sum(1 for item in results if item.is_success)
    total_pages = sum(item.page_count for item in results)
    total_chars = sum(item.total_char_count for item in results)

    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric(label="Uploaded PDFs", value=total_files)
    with col2:
        st.metric(label="Extracted Successfully", value=successful_files)
    with col3:
        st.metric(label="Total Pages", value=total_pages)
    with col4:
        st.metric(label="Extracted Characters", value=f"{total_chars:,}")


def render_extraction_results(results: Sequence[PDFExtractionResult]) -> None:
    """Render the summary table and per-file extraction details."""
    status_labels = {
        "success": "Extracted",
        "ocr_required": "OCR Required (Not Supported)",
        "error": "Failed",
    }

    summary_rows = [
        {
            "File Name": result.filename,
            "File Size": format_file_size(result.file_size_bytes),
            "Status": status_labels.get(result.status, result.status),
            "Pages": result.page_count,
            "Characters": f"{result.total_char_count:,}",
        }
        for result in results
    ]
    st.dataframe(summary_rows, use_container_width=True, hide_index=True)

    st.markdown("#### Extraction Details")
    for idx, result in enumerate(results):
        with st.container(border=True):
            header_col, stats_col = st.columns([2, 1])
            with header_col:
                st.markdown(f"**{result.filename}**")
                st.caption(f"Size: {format_file_size(result.file_size_bytes)}")
            with stats_col:
                st.caption(
                    f"Pages: **{result.page_count}** | "
                    f"Characters: **{result.total_char_count:,}**"
                )

            if result.status == "success":
                st.success(result.message)
                if result.empty_page_numbers:
                    pages_str = ", ".join(str(p) for p in result.empty_page_numbers)
                    st.info(
                        f"Pages with no extractable text (empty/blank): {pages_str}"
                    )

                with st.expander(
                    f"View Extracted Text ({result.page_count} page(s), "
                    f"{result.total_char_count:,} characters)"
                ):
                    st.text_area(
                        label=f"Extracted text for {result.filename}",
                        value=result.full_text,
                        height=300,
                        key=f"extracted_text_{idx}_{result.filename}",
                        label_visibility="collapsed",
                    )
            elif result.status == "ocr_required":
                st.warning(result.message)
            else:
                st.error(result.message)


def render_roadmap_panel() -> None:
    """Render planned downstream intelligence modules (not yet active)."""
    with st.container(border=True):
        st.subheader("Downstream Pipeline (Planned)")
        st.markdown(
            '<p class="section-caption">'
            "Embeddings, vector storage, and LLM Q&A will be built in subsequent phases."
            "</p>",
            unsafe_allow_html=True,
        )
        tab_rag, tab_summary = st.tabs(["Vector Indexing & Q&A", "Summarization"])
        with tab_rag:
            st.markdown(
                "- **Phase 3:** Text chunking, Sentence Transformers embeddings, and FAISS indexing.\n"
                "- **Phase 4:** Citation-backed RAG question answering over extracted pages."
            )
        with tab_summary:
            st.markdown(
                "- **Phase 5:** Structured single-document and multi-document summaries."
            )
