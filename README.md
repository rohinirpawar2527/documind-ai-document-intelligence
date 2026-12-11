# DocuMind – AI Document Intelligence Platform

**DocuMind** is a modular Retrieval-Augmented Generation (RAG) application built with Python and Streamlit that enables users to upload PDF documents, ask natural-language questions, receive accurate answers backed by verifiable source citations, and generate structured document summaries.

> **Current Status:** Phase 1 — Project Foundation, Architecture Setup, and Minimal Dashboard UI.

---

## Project Overview

Organizations and researchers regularly work with dense PDF reports, technical manuals, research papers, and contracts. DocuMind streamlines knowledge discovery by combining deterministic PDF parsing, dense semantic embeddings, fast local vector search, and LLM-powered synthesis into an intuitive interactive workspace.

In **Phase 1**, the repository establishes a clean software architecture, dependency configuration, environment variable management, and a minimal Streamlit dashboard with a PDF upload interface.

---

## Features Planned

- **Multi-PDF Document Ingestion:** Upload one or more PDF files with page-aware text extraction and metadata tracking.
- **Semantic Chunking & Vector Indexing:** Split documents into context-preserving chunks and store dense embeddings in a local FAISS vector index.
- **Citation-Backed Q&A:** Ask questions across uploaded documents and receive grounded answers with exact source file names, page numbers, and supporting excerpts.
- **Document Summarization:** Generate concise executive summaries and key takeaways for single or multiple documents.
- **Modular & Testable Architecture:** Clean separation between UI presentation, configuration, document ingestion, retrieval, and LLM orchestration.

---

## Technology Stack

| Layer | Technology | Role |
| :--- | :--- | :--- |
| **Language** | Python 3.10+ | Core application runtime |
| **Web Interface** | Streamlit | Interactive dashboard and document upload UI |
| **PDF Parsing** | PyMuPDF (`fitz`) | High-speed text and page metadata extraction |
| **RAG Orchestration** | LangChain | Text splitting, prompt pipelines, and retrieval chains |
| **Embeddings** | Sentence Transformers | Local dense vector embeddings for semantic search |
| **Vector Database** | FAISS | Fast local similarity search and index persistence |
| **Configuration** | python-dotenv | Environment-based configuration without hardcoded secrets |
| **Testing** | pytest | Unit and integration testing (upcoming phases) |

---

## Project Architecture (Planned)

DocuMind follows a layered, modular RAG architecture:

```text
+-------------------------------------------------------------------+
|                        Streamlit Web UI                           |
|   (app.py + src/ui.py: PDF Upload, Q&A Chat, Citations, Summary)  |
+---------------------------------+---------------------------------+
                                  |
                                  v
+-------------------------------------------------------------------+
|                    Application Orchestration                      |
|      (Config & Service Layer: src/config.py + RAG Pipeline)       |
+----------------+---------------------------------+----------------+
                 |                                 |
                 v                                 v
+--------------------------------+   +------------------------------+
|    Document Ingestion Pipeline |   |   Retrieval & Generation     |
|  1. PyMuPDF PDF Text & Pages   |   |  1. Query Embedding          |
|  2. LangChain Text Splitting   |   |  2. FAISS Top-k Search       |
|  3. Sentence-Transformers      |   |  3. Grounded Prompt + LLM    |
|  4. FAISS Index Persistence    |   |  4. Answer + Page Citations  |
+--------------------------------+   +------------------------------+
```

### Repository Structure

```text
DocuMind/
├── app.py                  # Streamlit application entry point
├── requirements.txt        # Python dependencies
├── README.md               # Project documentation
├── .gitignore              # Git exclusion rules (.env, venv, PDFs, vector DBs)
├── .env.example            # Environment variable template
├── src/                    # Core application modules
│   ├── __init__.py
│   ├── config.py           # Centralized configuration and path management
│   └── ui.py               # Modular Streamlit UI components
├── assets/                 # Static UI assets (images, icons, stylesheets)
├── data/                   # Local workspace data (PDFs/vector DBs ignored by Git)
├── tests/                  # Automated unit and integration tests
│   └── __init__.py
└── docs/                   # Architecture notes and design documentation
```

---

## Installation Instructions

### 1. Clone the Repository

```bash
git clone <your-repository-url>
cd DocuMind
```

### 2. Create and Activate a Virtual Environment

**Windows (PowerShell):**

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

**macOS / Linux:**

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure Environment Variables

Copy `.env.example` to `.env` and fill in values as needed in later phases:

**Windows (PowerShell):**

```powershell
Copy-Item .env.example .env
```

**macOS / Linux:**

```bash
cp .env.example .env
```

### 5. Run the Application Locally

```bash
streamlit run app.py
```

The application will open in your browser at `http://localhost:8501`.

---

## Future Development Roadmap

- **Phase 1 (Completed):** Project scaffolding, dependency setup, environment configuration, and minimal Streamlit homepage with PDF upload UI.
- **Phase 2 — Document Ingestion & Vector Store:** Implement PyMuPDF parsing, LangChain chunking, Sentence Transformers embedding generation, and local FAISS indexing.
- **Phase 3 — RAG Q&A with Source Citations:** Build retrieval chains, LLM integration via environment-configured API keys, and page-level citation rendering.
- **Phase 4 — Summarization & Workspace Controls:** Add structured document summarization, multi-document filtering, and index management controls.
- **Phase 5 — Evaluation, Testing & Deployment:** Add `pytest` test coverage, retrieval quality benchmarks, and containerization support.
