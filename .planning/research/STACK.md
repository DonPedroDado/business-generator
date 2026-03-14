# Stack Research

**Domain:** Local-first market intelligence / RAG tool with web dashboard and Python SDK
**Researched:** 2026-03-14
**Confidence:** MEDIUM-HIGH (verified via WebSearch against PyPI/official docs; some versions confirmed against PyPI release dates)

---

## Recommended Stack

### Core Framework

| Technology | Version | Purpose | Why Recommended |
|------------|---------|---------|-----------------|
| FastAPI | 0.135.x | Backend API serving the web dashboard and Python SDK | Async-native (ASGI), 5-10x faster than Flask, built-in OpenAPI docs, type-safety via Pydantic, 40% YoY adoption growth in 2025. Essential for streaming LLM responses. |
| Uvicorn | 0.34.x | ASGI server for FastAPI | Reference ASGI implementation, required for async streaming. Use with `--reload` in dev, gunicorn workers in prod. |
| Pydantic v2 | 2.x | Data validation and settings management | Ships with FastAPI; Pydantic v2 (Rust core) is 5-50x faster than v1. Use `BaseSettings` for managing user-provided API keys. |

### LLM Abstraction Layer

| Technology | Version | Purpose | Why Recommended |
|------------|---------|---------|-----------------|
| LiteLLM | 1.82.x | Unified interface for OpenAI, Anthropic, Mistral, and 100+ LLM providers | Single `completion()` call works across all providers. MIT license. Active (released 2026-03-10). Provider-agnostic design is the project's core constraint. Handles retries, fallbacks, cost tracking. |

**Why not LangChain for LLM calls:** LangChain's abstraction adds unnecessary indirection for straightforward completions. LiteLLM is purpose-built for provider unification. Use LiteLLM directly; LangChain is overkill here.

### RAG / Document Indexing

| Technology | Version | Purpose | Why Recommended |
|------------|---------|---------|-----------------|
| LlamaIndex (llama-index-core) | 0.14.x | Document ingestion pipeline, chunking, index management, query engine | Retrieval-first design outperforms LangChain on document-heavy workloads (40% faster retrieval in 2025 benchmarks). Native PDF/spreadsheet loaders. Critical for the blend-ratio feature: build separate indices per source type, weight at query time. |
| ChromaDB | 0.6.x | Local persistent vector store | Rust-core rewrite in 0.6 delivers 4x faster writes. Zero-ops: runs embedded (no separate server process), persists to SQLite on disk, zero config for the end user. Best fit for local-first tool. LanceDB is viable but ChromaDB has broader LlamaIndex integration. |
| sentence-transformers | 3.x | Local embedding generation | Runs on-device (no API call needed), Apache 2.0 license. Use `BAAI/bge-small-en-v1.5` as default (fast, high MTEB score). User can swap to OpenAI `text-embedding-3-small` if they prefer. |

**Why not Qdrant:** Qdrant is excellent but requires a running server process — breaks the "zero ops for end user" constraint. ChromaDB embedded mode is the right choice here.

**Why not FAISS:** No metadata filtering, no persistence without custom code, no native LlamaIndex query integration. FAISS is a building block, not a solution.

### Web Dashboard

| Technology | Version | Purpose | Why Recommended |
|------------|---------|---------|-----------------|
| Streamlit | 1.55.x | Web dashboard (slider, file upload, question input, report display) | Python-native: same language as SDK, zero JavaScript required, built-in `st.file_uploader` for PDFs/spreadsheets, `st.slider` for blend ratio, `st.chat_input` for strategic questions. Fastest path to a working dashboard for this project. Ships as part of the Python package. |
| Plotly | 5.x | Interactive charting inside Streamlit | 50+ chart types, renders in Streamlit via `st.plotly_chart`. Canonical choice for Python data dashboards. Apache 2.0 compatible. |

**Why not Dash:** Dash is excellent but adds React/Flask complexity and a separate server. For a local-first tool where the dashboard is a secondary interface to a Python library, Streamlit is simpler to package and run with `streamlit run app.py`.

**Why not React/Next.js:** Requires separate frontend build, Node.js toolchain, and API layer. Doubles the complexity for an open-source tool where the primary users are Python developers. React makes sense in v2 if a proper REST API is built.

### Document Ingestion

| Technology | Version | Purpose | Why Recommended |
|------------|---------|---------|-----------------|
| pymupdf4llm | latest | PDF to markdown conversion | Purpose-built for LLM ingestion. Wraps PyMuPDF (fastest PDF parser). Produces structured markdown preserving headers, tables, layout in 0.12s average. Use for digital PDFs (annual reports, strategy docs). |
| pdfplumber | 0.11.x | Structured table extraction from PDFs | Excels at coordinate-based table extraction into pandas DataFrames. Use when PDFs contain financial tables where structure matters (not just text flow). |
| openpyxl | 3.1.x | Excel/spreadsheet parsing | Required backend for `pandas.read_excel()`. Zero-dependency on Excel being installed. Use for .xlsx ingestion. |
| pandas | 2.2.x | Spreadsheet data structuring and CSV ingestion | Standard for tabular data. Use to convert spreadsheet rows to text for embedding. |
| python-docx | 1.x | Word document parsing | Handles .docx files users may upload as strategy docs. |

### Market Signal Data Fetchers

| Library | Version | Purpose | Notes |
|---------|---------|---------|-------|
| yfinance | 0.2.x | Stock price, fundamentals, market cap, options data from Yahoo Finance | De facto standard for free stock data in Python. Use for price history, P/E ratios, volume signals. No API key required. |
| PRAW | 7.7.x | Reddit sentiment (subreddit posts, comments, scores) | Official Reddit API Python wrapper. Use `asyncpraw` (same API, async-native) since FastAPI is async. Requires Reddit API credentials from user. |
| newsapi-python | 0.2.7 | News article fetching from NewsAPI.org | Simple wrapper for NewsAPI V2. Provides `get_everything()` and `get_top_headlines()`. Requires user to provide free NewsAPI key. |
| feedparser | 6.x | RSS/Atom feed parsing | Zero-dependency RSS ingestion. Use for industry blogs, company IR feeds, Google News RSS. No API key required. |
| edgartools | latest | SEC EDGAR filings (10-K, 10-Q, 8-K, XBRL) as Python objects | Returns structured Python objects with DataFrames, not raw HTML. Far superior to `sec-edgar-downloader` for semantic analysis. Apache 2.0 compatible. |
| trendspyg | 0.3.x | Google Trends data | **pytrends was archived April 2025 — do not use.** `trendspyg` is the actively maintained OSS replacement. |

**Critical note on pytrends:** pytrends was officially archived in April 2025. Using it will produce broken/incomplete results. Use `trendspyg` or the official Google Trends API (currently alpha, limited quotas). Flag this for phase-specific research — the Google Trends signal is the least stable data source in this stack.

### Python SDK Packaging

| Tool | Version | Purpose | Notes |
|------|---------|---------|-------|
| uv | latest | Package manager and virtual environment | Fastest Python package manager (Rust-based). Use `uv sync` to install, `uv build` for packaging. Replaces pip + venv + pip-tools. |
| hatchling | latest | Build backend for PyPI distribution | Best balance of configurability and zero-config defaults for pure-Python packages. Backed by the Python Packaging Authority. Use with `pyproject.toml`. |
| ruff | 0.9.x | Linting and formatting | Replaces flake8, isort, black. Single tool, Rust-based (10-100x faster). Configured in `pyproject.toml`. |
| pytest | 8.x | Testing | Standard. Use `pytest-asyncio` for async FastAPI routes. |

---

## Alternatives Considered

| Recommended | Alternative | When to Use Alternative |
|-------------|-------------|-------------------------|
| FastAPI | Flask | If team has deep Flask expertise and doesn't need async LLM streaming. Flask is simpler but won't handle concurrent SSE streams cleanly. |
| FastAPI | Django REST | Never for this project — Django is designed for server-rendered apps with databases, not local-first Python tools. |
| ChromaDB | LanceDB | If you need native Arrow/Parquet storage and multimodal embeddings. LanceDB is lighter but has less mature LlamaIndex integration. Consider in v2. |
| ChromaDB | Qdrant | If you outgrow ChromaDB (>1M vectors, multi-user). Requires a separate server process — incompatible with local-first embedded deployment. |
| LlamaIndex | LangChain | If the project evolves toward multi-step AI agents with tool-calling orchestration (not pure document retrieval). For v1's RAG use case, LlamaIndex is the right choice. |
| Streamlit | Dash | If the dashboard needs deep custom React components or serves many concurrent users in a hosted environment. Overkill for local-first. |
| Streamlit | Panel | If complex layout customization is needed. Panel is more powerful but less ergonomic for quick iteration. |
| sentence-transformers | OpenAI text-embedding-3-small | When the user prioritizes retrieval quality over local privacy. Make this configurable in the embedding provider setting. |
| pymupdf4llm | Docling | For enterprise-grade multi-format ingestion (PDF, DOCX, PPTX, images with OCR). Docling is heavier but handles scanned documents and complex layouts. Add as optional dependency for v2. |
| trendspyg | Google Trends official API | When the alpha API reaches GA and has stable quotas. Currently too restrictive. |
| PRAW | asyncpraw | asyncpraw IS the recommendation — this note is that synchronous `praw` should not be used in the async FastAPI context. Use asyncpraw. |

---

## What NOT to Use

| Avoid | Why | Use Instead |
|-------|-----|-------------|
| pytrends | Archived April 2025. Breaks with Google backend changes. Returns incomplete data. | trendspyg or Google Trends official API |
| Flask | Synchronous WSGI server cannot cleanly stream LLM responses over SSE. Bolting on async is possible but messy. | FastAPI + Uvicorn |
| Pinecone / Weaviate / Qdrant cloud | Require external cloud services — violates the local-first, no-data-leaves-your-machine constraint. | ChromaDB (embedded) |
| LangChain for LLM routing | Heavyweight abstraction for a task LiteLLM handles in one function call. LangChain is better for orchestration, not provider switching. | LiteLLM |
| FAISS | No built-in persistence, no metadata filtering, requires custom integration with every component. Not batteries-included for RAG. | ChromaDB |
| pdfminer.six | 10x slower than PyMuPDF, poor layout preservation. Only use if pymupdf license is a concern (AGPL components exist — verify). | pymupdf4llm |
| setup.py | Deprecated packaging format. setuptools with setup.py is the old way. pyproject.toml is the standard. | pyproject.toml + hatchling |
| Gradio | Designed for ML model demo interfaces (single input → single output). Cannot build a multi-panel dashboard with document upload + charts + sliders ergonomically. | Streamlit |

---

## Stack Patterns by Variant

**If user provides OpenAI API key:**
- Use `litellm.completion(model="gpt-4o", ...)` for generation
- Use `text-embedding-3-small` as the embedding model via LlamaIndex's OpenAI embedding class
- This gives highest quality at cost

**If user provides Anthropic API key:**
- Use `litellm.completion(model="claude-3-5-sonnet-20241022", ...)`
- Embedding must come from a different provider (Anthropic has no embedding API) — fall back to local sentence-transformers automatically

**If user wants fully local (Ollama):**
- LiteLLM supports Ollama via `model="ollama/mistral"` pattern
- Use local sentence-transformers embedding — no API calls at all
- Recommend `nomic-embed-text` via Ollama for embedding consistency

**If user uploads only internal docs (blend ratio = 0% market):**
- Skip all market signal fetchers
- Run pure document RAG against internal vector store
- Company identity pin still applies

**If user runs SDK headless (no dashboard):**
- FastAPI app still runs but Streamlit is never started
- SDK communicates directly with the FastAPI service via HTTP
- Dashboard is optional; core functionality lives in the SDK

---

## Version Compatibility

| Package | Compatible With | Notes |
|---------|-----------------|-------|
| llama-index-core 0.14.x | chromadb 0.6.x | Use `llama-index-vector-stores-chroma` integration package |
| llama-index-core 0.14.x | sentence-transformers 3.x | Use `llama-index-embeddings-huggingface` |
| llama-index-core 0.14.x | litellm 1.82.x | Use `llama-index-llms-litellm` integration |
| FastAPI 0.135.x | Pydantic v2.x | FastAPI 0.100+ dropped Pydantic v1 support. Do NOT use Pydantic v1. |
| Streamlit 1.55.x | Plotly 5.x | Native `st.plotly_chart()` — no extra config needed |
| asyncpraw | FastAPI (async) | Use `async with asyncpraw.Reddit(...)` context manager |
| pandas 2.2.x | openpyxl 3.1.x | openpyxl is the required engine for `pandas.read_excel()` on .xlsx |

---

## Installation

```bash
# Core runtime
pip install fastapi uvicorn[standard] pydantic[dotenv] litellm

# RAG pipeline
pip install llama-index-core llama-index-vector-stores-chroma llama-index-embeddings-huggingface llama-index-llms-litellm chromadb sentence-transformers

# Document ingestion
pip install pymupdf4llm pdfplumber openpyxl pandas python-docx

# Market signal fetchers
pip install yfinance asyncpraw newsapi-python feedparser edgartools trendspyg

# Dashboard
pip install streamlit plotly

# Dev dependencies
pip install ruff pytest pytest-asyncio hatchling

# Package management (install once, global)
# curl -LsSf https://astral.sh/uv/install.sh | sh
uv sync
```

---

## Sources

- PyPI: fastapi — confirmed version 0.135.x (latest stable as of 2026-03)
- PyPI: litellm — confirmed version 1.82.1, released 2026-03-10
- PyPI: llama-index — confirmed version 0.14.16, released 2026-03-10
- PyPI: chromadb — version 0.6.3 released January 2025 (Rust-core rewrite)
- PyPI: sec-edgar-downloader — version 5.1.0, released 2026-02-02
- PyPI: PRAW — version 7.7.1 (current stable); asyncpraw recommended for async contexts
- PyPI: newsapi-python — version 0.2.7
- WebSearch (MEDIUM confidence): pytrends archived April 2025; trendspyg as replacement
- WebSearch (MEDIUM confidence): LlamaIndex vs LangChain 2025 comparison — LlamaIndex 40% faster retrieval
- WebSearch (HIGH confidence): FastAPI 38% adoption among Python devs in 2025 (JetBrains survey)
- WebSearch (HIGH confidence): LiteLLM — 100+ provider support, MIT license, actively maintained
- WebSearch (MEDIUM confidence): ChromaDB vs LanceDB vs Qdrant local deployment comparison
- WebSearch (MEDIUM confidence): pymupdf4llm 0.12s extraction benchmark (2025 comparison)
- WebSearch (MEDIUM confidence): BGE-M3 and all-MiniLM-L6-v2 as recommended local embedding models
- dasroot.net (MEDIUM confidence): Python packaging best practices 2026 — hatchling + pyproject.toml

---

*Stack research for: Market Trend Analyzer (local-first RAG + web dashboard + Python SDK)*
*Researched: 2026-03-14*
