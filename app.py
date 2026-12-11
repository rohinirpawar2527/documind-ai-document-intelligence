"""Entry point for the DocuMind Streamlit web application."""

import streamlit as st

from src.config import CONFIG
from src.ui import (
    inject_custom_styles,
    render_capabilities_panel,
    render_hero_banner,
    render_overview_metrics,
    render_sidebar,
    render_upload_section,
)


def configure_page() -> None:
    """Configure Streamlit page metadata and layout."""
    st.set_page_config(
        page_title=f"{CONFIG.app_name} | {CONFIG.app_tagline}",
        page_icon="📄",
        layout="wide",
        initial_sidebar_state="expanded",
    )


def main() -> None:
    """Render the DocuMind Phase 1 dashboard."""
    configure_page()
    inject_custom_styles()
    render_sidebar()
    render_hero_banner()
    render_overview_metrics()

    st.markdown("")
    left_col, right_col = st.columns([1.25, 1.0], gap="large")
    with left_col:
        render_upload_section()
    with right_col:
        render_capabilities_panel()


if __name__ == "__main__":
    main()
