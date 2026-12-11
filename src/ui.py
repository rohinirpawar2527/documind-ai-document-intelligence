"""Reusable Streamlit UI components for the DocuMind Phase 1 dashboard."""

import streamlit as st

from src.config import CONFIG


def inject_custom_styles() -> None:
    """Apply lightweight CSS styling for a modern dashboard look."""
    st.markdown(
        """
        <style>
            .block-container {
                padding-top: 2rem;
                padding-bottom: 2.5rem;
                max-width: 1180px;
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
                max-width: 780px;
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
    """Render sidebar branding, architecture status, and environment overview."""
    with st.sidebar:
        st.markdown(f"### 📄 {CONFIG.app_name}")
        st.caption(CONFIG.app_tagline)
        st.divider()

        st.markdown("#### Platform Status")
        st.info(f"**Current Milestone:**\n{CONFIG.phase_label}")

        st.markdown("#### Planned Pipeline Stack")
        st.markdown(
            "- **Parsing:** PyMuPDF\n"
            "- **Orchestration:** LangChain\n"
            "- **Embeddings:** Sentence Transformers\n"
            "- **Vector Store:** FAISS\n"
            "- **Interface:** Streamlit"
        )

        st.divider()
        st.markdown("#### Environment")
        st.caption(f"Mode: `{CONFIG.app_env}`")
        st.caption(f"Target Embeddings: `{CONFIG.embedding_model}`")


def render_hero_banner() -> None:
    """Render the main DocuMind branding and project overview header."""
    st.markdown(
        f"""
        <div class="documind-hero">
            <span class="documind-badge">{CONFIG.phase_label}</span>
            <h1>{CONFIG.app_name}</h1>
            <p>
                <strong>{CONFIG.app_tagline}</strong> — Upload PDF documents, ask grounded
                questions about their contents, inspect verifiable source citations, and
                generate structured document summaries through a modular RAG architecture.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_overview_metrics() -> None:
    """Render high-level workspace status cards across the top of the dashboard."""
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric(label="Ingestion Interface", value="Ready", delta="PDF Upload UI")
    with col2:
        st.metric(label="Vector Index", value="Planned", delta="FAISS (Phase 2)")
    with col3:
        st.metric(label="Q&A & Citations", value="Planned", delta="RAG (Phase 3)")
    with col4:
        st.metric(label="Summarization", value="Planned", delta="Phase 4")


def render_upload_section() -> None:
    """Render the PDF upload interface (UI only, no RAG processing yet)."""
    with st.container(border=True):
        st.subheader("1. Document Upload Workspace")
        st.markdown(
            '<p class="section-caption">'
            "Select one or more PDF files to stage them in the workspace. "
            "Text extraction and vector indexing will be connected in Phase 2."
            "</p>",
            unsafe_allow_html=True,
        )

        uploaded_files = st.file_uploader(
            label="Upload PDF documents",
            type=["pdf"],
            accept_multiple_files=True,
            help=(
                f"Supported format: PDF. Planned max size per file: "
                f"{CONFIG.max_upload_size_mb} MB."
            ),
        )

        if uploaded_files:
            st.success(f"{len(uploaded_files)} PDF file(s) staged in the UI.")
            file_rows = [
                {
                    "File Name": uploaded_file.name,
                    "Size (KB)": round(uploaded_file.size / 1024, 2),
                    "MIME Type": uploaded_file.type or "application/pdf",
                    "Status": "Staged (Processing not enabled in Phase 1)",
                }
                for uploaded_file in uploaded_files
            ]
            st.dataframe(file_rows, use_container_width=True, hide_index=True)
        else:
            st.info(
                "No PDFs uploaded yet. Use the uploader above to preview how "
                "documents enter the DocuMind workspace."
            )

        st.button(
            "Process & Index Documents (Available in Phase 2)",
            disabled=True,
            use_container_width=True,
        )


def render_capabilities_panel() -> None:
    """Render planned intelligence modules and architecture overview."""
    with st.container(border=True):
        st.subheader("2. Intelligence Modules (Planned)")
        st.markdown(
            '<p class="section-caption">'
            "Core capabilities being built across upcoming milestones."
            "</p>",
            unsafe_allow_html=True,
        )

        tab_qa, tab_summary, tab_arch = st.tabs(
            ["Grounded Q&A", "Summarization", "Architecture"]
        )

        with tab_qa:
            st.markdown(
                "**Citation-Backed Question Answering**\n\n"
                "- Semantic chunk retrieval via FAISS and Sentence Transformers\n"
                "- Grounded answers constrained to uploaded document context\n"
                "- Page-level and chunk-level source citations\n\n"
                "*Status: Scheduled for Phase 3 (not active yet).*"
            )

        with tab_summary:
            st.markdown(
                "**Structured Document Summarization**\n\n"
                "- Executive overview and key takeaways extraction\n"
                "- Support for single-document and multi-document synthesis\n"
                "- Configurable summary depth\n\n"
                "*Status: Scheduled for Phase 4 (not active yet).*"
            )

        with tab_arch:
            st.markdown(
                "**Modular RAG Pipeline**\n\n"
                "1. **Ingestion (`PyMuPDF`):** Extract clean text and page metadata.\n"
                "2. **Chunking (`LangChain`):** Split text with overlap for context continuity.\n"
                "3. **Embeddings (`Sentence Transformers`):** Encode chunks into dense vectors.\n"
                "4. **Retrieval (`FAISS`):** Similarity search for top-k relevant passages.\n"
                "5. **Generation:** Synthesize grounded answers with citations."
            )
