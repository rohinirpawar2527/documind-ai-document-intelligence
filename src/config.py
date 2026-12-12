"""Application configuration and workspace path management for DocuMind."""

from dataclasses import dataclass
import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent

# Load environment variables from `.env` if present without overriding system vars.
load_dotenv(BASE_DIR / ".env")


@dataclass(frozen=True)
class AppConfig:
    """Centralized configuration for the DocuMind platform."""

    app_name: str = os.getenv("APP_NAME", "DocuMind")
    app_tagline: str = "AI Document Intelligence Platform"
    app_env: str = os.getenv("APP_ENV", "development")
    phase_label: str = "Phase 3: Intelligent Text Chunking"
    embedding_model: str = os.getenv(
        "EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2"
    )
    data_dir: Path = BASE_DIR / "data"
    assets_dir: Path = BASE_DIR / "assets"
    docs_dir: Path = BASE_DIR / "docs"
    vector_store_dir: Path = BASE_DIR / os.getenv(
        "VECTOR_STORE_DIR", "data/vector_store"
    )
    max_upload_size_mb: int = 25
    default_chunk_size: int = 500
    default_chunk_overlap: int = 100


CONFIG = AppConfig()
