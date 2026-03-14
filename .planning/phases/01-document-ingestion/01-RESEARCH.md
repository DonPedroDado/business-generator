# Phase 1: Document Ingestion - Research

**Researched:** 2026-03-14
**Domain:** Document parsing (PDF, XLSX/CSV, DOCX), vector storage (ChromaDB), web crawling, Python project scaffold
**Confidence:** HIGH

---

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions

**Chunking Strategy**
- Structure-aware chunking — split at natural boundaries (paragraphs, headings, table rows), not fixed byte/token positions
- Target chunk size: 512 tokens
- Overlap: 10% (~50 tokens) between consecutive chunks to prevent hard boundary cuts
- XLSX/CSV: row-by-row chunking — each row (or small group of rows) becomes its own chunk with the header row prepended to every chunk for column context

**Quality Gates**
- On partial parse failure: ingest what succeeded, emit a warning for each failed page/section — no silent failures, no all-or-nothing rejection
- A chunk is discarded if it is under ~20 tokens OR has >30% non-ASCII character ratio (garbled OCR/encoding indicator)
- Scanned image PDFs: fail clearly with a human-readable explanation ("This PDF appears to be a scanned image and requires OCR, which is not supported in v1") — no fallback attempt, no partial garbage ingestion
- Minimum success threshold: Claude's discretion — planner should consider document size context

**URL Crawler Scope**
- Depth limit: 2 (submitted URL + one level of links from that page)
- Domain restriction: same domain only — never follow links to external domains
- Page cap: 50 pages per crawl job
- JavaScript-heavy pages: static HTTP fetch only in v1; flag sparse content clearly, no Playwright fallback

**Duplicate Handling**
- Detection: SHA-256 content hash — content-based, not filename-based
- On duplicate: replace silently — remove old chunks from ChromaDB, ingest new version
- Near-duplicates: treated as separate documents — no fuzzy comparison in v1

### Claude's Discretion
- Minimum ingestion success threshold (context-sensitive based on document length)
- Exact non-ASCII threshold for garbled detection (30% is a starting point)
- Handling of password-protected PDFs (likely: fail clearly)
- ChromaDB collection naming and metadata schema for internal_docs

### Deferred Ideas (OUT OF SCOPE)
- OCR support for scanned PDFs — v2 candidate, adds Tesseract dependency
- JavaScript rendering via Playwright for SPA crawls — v2 candidate
- Near-duplicate detection across document versions — v2 candidate
- Password-protected document support — not discussed, likely v2
</user_constraints>

---

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|-----------------|
| INGEST-01 | User can upload PDF documents and receive clear feedback on parse success or failure (silent failures are not acceptable) | pymupdf4llm `page_chunks=True` returns per-page results; pdfplumber for table-heavy pages; scanned-PDF detection via zero-text-yield check |
| INGEST-02 | User can upload XLSX/CSV spreadsheets with table-aware parsing that preserves row/column structure | openpyxl row iteration + pandas for CSV; header-prepend chunking strategy documented |
| INGEST-03 | User can upload DOCX/Word documents | python-docx 1.2.0 paragraph + table iteration; structure-boundary chunking |
| INGEST-04 | User can provide a website URL for the tool to crawl and index as internal context | crawl4ai 0.8.0 `BFSDeepCrawlStrategy(max_depth=2, include_external=False, max_pages=50)` |
| INGEST-05 | User can view and manage the list of ingested documents (see what's indexed, remove entries) | ChromaDB `collection.delete(where={"doc_id": ...})`; metadata schema with `doc_id`, `source_hash`, `filename`, `ingested_at` |
</phase_requirements>

---

## Summary

Phase 1 builds the ingestion pipeline that underpins every downstream phase. The greenfield nature means patterns established here (ChromaDB schema, chunk shape, result types) become the contract for Phases 2, 3, 5, and 7. The primary risk is getting the ChromaDB metadata schema wrong early — it is expensive to change after Phase 2 has written identity-generation code that assumes particular field names.

The PDF parsing story has a clear two-library strategy: pymupdf4llm (v1.27.2.1) handles standard digital PDFs with excellent Markdown output and per-page chunk dicts, while pdfplumber (v0.11.9) handles table-heavy documents where precise cell extraction matters. Scanned-PDF detection is straightforward: if `to_markdown(page_chunks=True)` returns chunks with empty or near-empty `text` fields across all pages, the document is a scanned image — fail clearly per the locked decision.

crawl4ai (v0.8.0) is the right choice for web crawling: it natively supports `BFSDeepCrawlStrategy` with `max_depth`, `include_external=False`, and `max_pages` parameters that map exactly to the locked decisions. It outputs clean Markdown optimized for RAG. The Playwright dependency in crawl4ai is present but not invoked by default for static HTTP crawls — the static path (HttpxHttpClient) is the v1 path.

**Primary recommendation:** Use uv + pyproject.toml for project scaffold, pymupdf4llm + pdfplumber for PDFs, openpyxl + pandas for spreadsheets, python-docx for DOCX, crawl4ai for web crawls, and ChromaDB 1.5.5 with a well-defined metadata schema as the single output store.

---

## Standard Stack

### Core

| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| chromadb | 1.5.5 | Embedded vector store — `internal_docs` collection | Embedded (no server), persistent, Python-native, built-in metadata filtering and deletion |
| sentence-transformers | latest | Embedding model host | ChromaDB's default embedding function uses `all-MiniLM-L6-v2` from this package |
| pymupdf4llm | 1.27.2.1 | PDF → Markdown/chunks with page-level metadata | Production-stable, PyMuPDF-backed, returns `page_chunks` dicts with text + tables + toc_items |
| pdfplumber | 0.11.9 | PDF table extraction (table-heavy documents) | Handles nested/irregular tables, explicit cell boundaries, multi-page tables |
| python-docx | 1.2.0 | DOCX paragraph + table extraction | Standard library for DOCX, exposes `doc.paragraphs` and `doc.tables` with structure intact |
| openpyxl | 3.1.5 | XLSX row/column iteration | Handles merged cells, named ranges; gives raw cell access for header-prepend chunking |
| pandas | latest stable | CSV parsing + XLSX fallback | `read_csv(chunksize=...)` for large CSVs; `read_excel()` for multi-sheet XLSX |
| crawl4ai | 0.8.0 | Web crawl with depth/domain control | `BFSDeepCrawlStrategy` matches locked decisions exactly; Markdown output; RAG-optimized |
| tiktoken | latest | Token counting for chunk size enforcement | Fast BPE tokenizer; use `cl100k_base` encoding for approximate token counts |

### Supporting

| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| httpx | latest | HTTP client for URL health-check / JS-detection pre-flight | Already a crawl4ai dependency; use directly for pre-crawl HEAD requests |
| beautifulsoup4 | latest | HTML parsing fallback / sparse-content detection | When crawl4ai returns minimal text; parse raw HTML to check content density |
| pytest | latest | Test framework | All unit and integration tests for ingestion pipeline |
| pytest-asyncio | latest | Async test support | crawl4ai uses async; needed for crawl integration tests |

### Alternatives Considered

| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| pymupdf4llm | pypdf, pdfminer.six | pymupdf4llm gives structured Markdown + table detection in one call; others require manual table-handling |
| crawl4ai | scrapy, httpx+bs4 custom | crawl4ai has built-in depth/domain limits + RAG-ready Markdown; custom crawler needs all that built from scratch |
| openpyxl (XLSX) | xlrd | xlrd dropped XLSX support in v2.0; openpyxl is the only maintained option for xlsx |
| tiktoken | transformers tokenizer | tiktoken is 100x faster; `cl100k_base` gives reasonable approximation regardless of final LLM choice |

### Installation

```bash
uv add chromadb pymupdf4llm pdfplumber python-docx openpyxl pandas crawl4ai tiktoken httpx beautifulsoup4
uv add --dev pytest pytest-asyncio
```

---

## Architecture Patterns

### Recommended Project Structure

```
src/
├── business_generator/
│   ├── __init__.py
│   ├── ingestion/
│   │   ├── __init__.py
│   │   ├── pipeline.py          # IngestResult dataclass + public ingest() entry point
│   │   ├── parsers/
│   │   │   ├── pdf.py           # pymupdf4llm + pdfplumber
│   │   │   ├── spreadsheet.py   # openpyxl + pandas
│   │   │   ├── docx.py          # python-docx
│   │   │   └── web.py           # crawl4ai
│   │   ├── chunker.py           # structure-aware chunking + quality gates
│   │   ├── store.py             # ChromaDB client + collection management
│   │   └── duplicate.py         # SHA-256 hash + replace logic
│   └── config.py                # paths, constants, DB path
tests/
├── conftest.py                  # shared fixtures (tmp ChromaDB, sample files)
├── test_pdf.py
├── test_spreadsheet.py
├── test_docx.py
├── test_web.py
├── test_chunker.py
└── test_store.py
pyproject.toml
uv.lock
```

### Pattern 1: IngestResult — Typed Return Contract

**What:** Every parser returns a single `IngestResult` dataclass. This is the ingestion API contract consumed by Phase 2 (identity generation) and Phase 5 (score fusion).

**When to use:** Every public ingestion entry point — `ingest_pdf()`, `ingest_xlsx()`, `ingest_docx()`, `ingest_url()`.

```python
# Source: project convention — establishes Phase 2/5 contract
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional

class IngestStatus(Enum):
    SUCCESS = "success"
    PARTIAL = "partial"       # some pages/sections failed
    FAILURE = "failure"       # nothing was ingested

@dataclass
class IngestResult:
    status: IngestStatus
    doc_id: str               # SHA-256 of content — stable identifier
    filename: str
    chunks_stored: int
    chunks_discarded: int
    warnings: list[str] = field(default_factory=list)
    error: Optional[str] = None   # set on FAILURE, human-readable
```

### Pattern 2: ChromaDB Metadata Schema

**What:** Every chunk stored in `internal_docs` carries a fixed metadata dict. Consistent schema enables INGEST-05 (list/remove) and downstream retrieval filtering.

**When to use:** All `collection.add()` calls across all parsers.

```python
# Source: ChromaDB docs — metadata values must be str, int, float, or bool
metadata = {
    "doc_id": "sha256:<hex>",          # str — content hash, links all chunks of a document
    "filename": "annual_report.pdf",   # str — display name
    "source_type": "pdf",              # str — pdf | xlsx | csv | docx | web
    "source_url": "",                  # str — populated for web crawls; empty string otherwise
    "page_or_row": 3,                  # int — page number (PDF/DOCX) or row index (XLSX/CSV)
    "ingested_at": "2026-03-14T12:00:00Z",  # str ISO-8601
    "chunk_index": 0,                  # int — position within document
    "total_chunks": 42,                # int — total chunks for this doc_id
}
```

**Pitfall:** ChromaDB metadata values cannot be `None` — use empty string `""` as null sentinel for optional fields, not Python `None`.

### Pattern 3: Scanned PDF Detection

**What:** After calling `pymupdf4llm.to_markdown(path, page_chunks=True)`, check text yield. If ALL pages have empty or near-empty text (< 20 tokens each), the document is a scanned image.

**When to use:** Before any chunking logic; gate at the parser entry point.

```python
# Source: pymupdf4llm behavior — scanned pages yield empty text strings
def detect_scanned_pdf(chunks: list[dict]) -> bool:
    """Returns True if document appears to be a scanned image PDF."""
    if not chunks:
        return True
    non_empty = sum(1 for c in chunks if len(c.get("text", "").split()) > 5)
    return non_empty == 0

# Usage in parser:
chunks = pymupdf4llm.to_markdown(path, page_chunks=True)
if detect_scanned_pdf(chunks):
    return IngestResult(
        status=IngestStatus.FAILURE,
        doc_id="",
        filename=filename,
        chunks_stored=0,
        chunks_discarded=0,
        error="This PDF appears to be a scanned image and requires OCR, which is not supported in v1."
    )
```

### Pattern 4: Duplicate Replace Flow

**What:** Before ingesting any document, compute SHA-256 of file bytes. If `doc_id` already exists in ChromaDB, delete all chunks with that `doc_id` and re-ingest.

**When to use:** Top of every `ingest_*()` function.

```python
# Source: ChromaDB delete-by-metadata pattern
import hashlib

def compute_doc_id(content: bytes) -> str:
    return "sha256:" + hashlib.sha256(content).hexdigest()

def replace_if_exists(collection, doc_id: str) -> int:
    """Delete existing chunks for doc_id. Returns count deleted."""
    existing = collection.get(where={"doc_id": doc_id}, include=[])
    if existing["ids"]:
        collection.delete(where={"doc_id": doc_id})
        return len(existing["ids"])
    return 0
```

### Pattern 5: crawl4ai BFS Web Crawl (Static Only)

**What:** Use `BFSDeepCrawlStrategy` with the exact parameters matching locked decisions. crawl4ai uses `HttpxHttpClient` for static fetches (no Playwright invocation unless explicitly configured).

**When to use:** `ingest_url()` implementation.

```python
# Source: crawl4ai 0.8.0 deep crawling docs
import asyncio
from crawl4ai import AsyncWebCrawler, CrawlerRunConfig
from crawl4ai.deep_crawling import BFSDeepCrawlStrategy

async def crawl_url(start_url: str) -> list[dict]:
    strategy = BFSDeepCrawlStrategy(
        max_depth=2,
        include_external=False,
        max_pages=50,
    )
    config = CrawlerRunConfig(deep_crawl_strategy=strategy)
    async with AsyncWebCrawler() as crawler:
        results = await crawler.arun(url=start_url, config=config)
    # results is a list; each item has .markdown and .url
    return [{"url": r.url, "markdown": r.markdown} for r in results if r.success]
```

### Pattern 6: XLSX Row-by-Row Chunking with Header Prepend

**What:** Read sheet with openpyxl; extract header row once; for each data row produce one chunk string formatted as `"HEADERS: col1 | col2 | col3\nROW: val1 | val2 | val3"`.

**When to use:** XLSX/CSV parser chunker.

```python
# Source: openpyxl row iteration pattern
import openpyxl

def xlsx_to_chunks(path: str, sheet_name: str = None) -> list[str]:
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    ws = wb[sheet_name] if sheet_name else wb.active
    rows = list(ws.iter_rows(values_only=True))
    if not rows:
        return []
    headers = [str(h) if h is not None else "" for h in rows[0]]
    header_line = "HEADERS: " + " | ".join(headers)
    chunks = []
    for row in rows[1:]:
        values = [str(v) if v is not None else "" for v in row]
        row_line = "ROW: " + " | ".join(values)
        chunks.append(f"{header_line}\n{row_line}")
    return chunks
```

### Anti-Patterns to Avoid

- **Fixed-size byte/token splitting:** Splits mid-sentence, mid-table-row. Use structural boundaries (paragraph end, table row boundary, heading). Locked decision.
- **Storing `None` in ChromaDB metadata:** Causes silent serialization errors. Always use `""` as null sentinel for string fields.
- **All-or-nothing PDF rejection:** If page 3 fails to parse but pages 1-2 and 4-50 succeed, ingest the successes and emit a warning for page 3. Locked decision.
- **Filename-based duplicate detection:** Same file uploaded with different name = double ingestion. Use SHA-256 content hash. Locked decision.
- **Ignoring HNSW config immutability:** ChromaDB HNSW parameters (vector space, M, ef_construction) cannot be changed after collection creation. Set correctly at collection creation time in Wave 0.
- **Lazy ChromaDB client creation:** Create `PersistentClient` once at startup; do not re-instantiate per request (expensive disk I/O on every call).

---

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| PDF → text/Markdown | Custom PDF text extractor | pymupdf4llm | Handles multi-column layouts, bold/italic, heading detection, table detection, TOC — 10K+ lines of edge cases |
| PDF table extraction | Custom line/cell parser | pdfplumber | Handles implicit table borders (alignment-only), multi-line cells, nested tables |
| Web crawl with domain scoping | Custom BFS URL queue | crawl4ai BFSDeepCrawlStrategy | Built-in domain filter, depth limit, page cap, dedup, RAG-ready Markdown output |
| Token counting | Character-based approximation | tiktoken | BPE tokenization differs 30-50% from character counts for non-ASCII content; tiktoken is exact |
| Vector similarity storage | Custom numpy store | ChromaDB PersistentClient | HNSW indexing, metadata filtering, persistent storage, collection management — not trivially reproducible |
| DOCX table traversal | XML parsing via zipfile | python-docx | OOXML table structure has merged cells, nested tables, row spans — python-docx handles the XML complexity |

**Key insight:** The document parsing domain has extraordinary surface area. Even "simple" PDF text extraction requires handling multi-column layouts, right-to-left text, ligatures, and encoding issues that took years to get right in established libraries.

---

## Common Pitfalls

### Pitfall 1: ChromaDB Metadata `None` Values

**What goes wrong:** Storing `None` for optional metadata fields (e.g., `source_url` for a PDF) causes ChromaDB to raise a serialization error or silently drop the field, breaking metadata filtering queries later.

**Why it happens:** Python code naturally uses `None` for missing values; ChromaDB's metadata store only accepts `str`, `int`, `float`, `bool`.

**How to avoid:** Define a metadata schema with explicit defaults — `""` for optional strings, `0` for optional ints. Enforce via a `build_metadata()` helper that all parsers call.

**Warning signs:** `ValueError: Expected metadata value to be a str, int, float or bool` at insert time.

### Pitfall 2: HNSW Parameters Frozen at Collection Creation

**What goes wrong:** Creating `internal_docs` collection without specifying HNSW parameters, then discovering later (Phase 5) that cosine similarity is needed but the collection was created with L2 distance.

**Why it happens:** ChromaDB's HNSW index is immutable post-creation — you cannot call `.modify()` to change the distance function.

**How to avoid:** In Wave 0 scaffold, explicitly create the collection with `metadata={"hnsw:space": "cosine"}`. Document this as the permanent schema decision.

**Warning signs:** Query results ranked incorrectly; unexpected distance values in returned metadata.

### Pitfall 3: Scanned PDF Silent Success

**What goes wrong:** pymupdf4llm processes a scanned PDF and returns chunks with empty `text` fields. If the zero-token check is missing, 0 valid chunks are stored and the document appears ingested (no error raised) but is unqueryable.

**Why it happens:** pymupdf4llm does not raise an exception for scanned PDFs — it returns empty strings. OCR auto-triggering requires `opencv-python` + Tesseract; without them, scanned pages silently yield nothing.

**How to avoid:** After `to_markdown(page_chunks=True)`, check total text yield before calling ChromaDB. If yield is below threshold (e.g., < 20 words total for a multi-page document), return `IngestStatus.FAILURE` with the locked error message.

**Warning signs:** `chunks_stored=0` with `status=SUCCESS` — an impossible combination that indicates missing gate logic.

### Pitfall 4: crawl4ai Playwright Bootstrap on First Run

**What goes wrong:** crawl4ai 0.8.0 requires a one-time `playwright install` bootstrap. On a clean install, the first `AsyncWebCrawler()` call may fail with a browser-not-found error even though you intend to use static HTTP only.

**Why it happens:** crawl4ai imports Playwright at module level. The HttpxHttpClient path avoids launching a browser, but the Playwright binary must still be present for the import to succeed cleanly on some platforms.

**How to avoid:** Add `playwright install chromium --with-deps` to the project setup instructions (Wave 0). Wrap the crawl call in try/except to surface a clear error if Playwright is not installed.

**Warning signs:** `playwright._impl._errors.Error: Executable doesn't exist` on first crawl attempt.

### Pitfall 5: Sparse-Content JavaScript Pages Silently Returning Short Markdown

**What goes wrong:** A URL that requires JavaScript to render returns a sparse HTML shell. crawl4ai fetches it statically, returns 5-10 words of Markdown. This gets chunked and stored as if it were full content.

**Why it happens:** Static HTTP fetch returns the pre-hydration HTML — a skeleton without the dynamic content.

**How to avoid:** After crawl, check each page's Markdown word count. If below a threshold (suggest 50 words), emit a warning: `"Page at {url} appears to require JavaScript rendering, which is not supported."` Do not store the sparse content.

**Warning signs:** Ingested web documents with very low `total_chunks` counts relative to expected content size.

### Pitfall 6: ChromaDB PersistentClient Path Relative vs Absolute

**What goes wrong:** `chromadb.PersistentClient(path="./chroma_db")` stores data relative to the current working directory, which varies depending on how the process is launched (CLI, test runner, Streamlit).

**Why it happens:** The path is not anchored; different launch contexts resolve it differently.

**How to avoid:** Always derive the ChromaDB path from a project-level constant that resolves relative to the package root at import time: `DB_PATH = Path(__file__).parent.parent.parent / "data" / "chroma_db"`.

---

## Code Examples

Verified patterns from official sources and documentation:

### ChromaDB — Create Collection with Cosine Distance (Wave 0)

```python
# Source: ChromaDB docs — metadata key "hnsw:space" controls distance function
import chromadb
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent.parent.parent / "data" / "chroma_db"

def get_client() -> chromadb.PersistentClient:
    return chromadb.PersistentClient(path=str(DB_PATH))

def get_or_create_internal_docs_collection(client: chromadb.PersistentClient):
    return client.get_or_create_collection(
        name="internal_docs",
        metadata={"hnsw:space": "cosine"},
        # embedding_function defaults to SentenceTransformerEmbeddingFunction(all-MiniLM-L6-v2)
    )
```

### ChromaDB — Add Chunks with Metadata

```python
# Source: ChromaDB Python Collection API
def store_chunks(collection, doc_id: str, chunks: list[str], metadatas: list[dict]) -> None:
    ids = [f"{doc_id}::chunk::{i}" for i in range(len(chunks))]
    collection.add(
        ids=ids,
        documents=chunks,
        metadatas=metadatas,
    )
```

### ChromaDB — Delete All Chunks for a Document

```python
# Source: ChromaDB delete-by-where-filter pattern
def delete_document(collection, doc_id: str) -> int:
    result = collection.get(where={"doc_id": doc_id}, include=[])
    if result["ids"]:
        collection.delete(where={"doc_id": doc_id})
    return len(result["ids"])
```

### ChromaDB — List All Ingested Documents (INGEST-05)

```python
# Source: ChromaDB get() with include parameter
def list_documents(collection) -> list[dict]:
    """Return one summary row per unique doc_id."""
    result = collection.get(include=["metadatas"])
    seen = {}
    for meta in result["metadatas"]:
        doc_id = meta["doc_id"]
        if doc_id not in seen:
            seen[doc_id] = {
                "doc_id": doc_id,
                "filename": meta["filename"],
                "source_type": meta["source_type"],
                "ingested_at": meta["ingested_at"],
                "total_chunks": meta["total_chunks"],
            }
    return list(seen.values())
```

### Quality Gate — Chunk Discard Logic

```python
# Source: project convention — implements locked discard rules
import tiktoken

_ENCODER = tiktoken.get_encoding("cl100k_base")

def token_count(text: str) -> int:
    return len(_ENCODER.encode(text))

def non_ascii_ratio(text: str) -> float:
    if not text:
        return 1.0
    non_ascii = sum(1 for c in text if ord(c) > 127)
    return non_ascii / len(text)

def is_valid_chunk(text: str, min_tokens: int = 20, max_non_ascii: float = 0.30) -> bool:
    if token_count(text) < min_tokens:
        return False
    if non_ascii_ratio(text) > max_non_ascii:
        return False
    return True
```

### pymupdf4llm — PDF Ingestion with Per-Page Error Handling

```python
# Source: pymupdf4llm API docs — page_chunks=True returns list[dict]
import pymupdf4llm

def parse_pdf(path: str) -> tuple[list[str], list[str]]:
    """
    Returns (valid_text_chunks, warnings).
    Raises ValueError if document appears to be a scanned image.
    """
    page_chunks = pymupdf4llm.to_markdown(path, page_chunks=True)

    # Scanned PDF detection
    total_text = " ".join(c.get("text", "") for c in page_chunks)
    if len(total_text.split()) < 20:
        raise ValueError(
            "This PDF appears to be a scanned image and requires OCR, "
            "which is not supported in v1."
        )

    valid_chunks = []
    warnings = []
    for chunk in page_chunks:
        page_num = chunk.get("metadata", {}).get("page", "?")
        text = chunk.get("text", "")
        if not text.strip():
            warnings.append(f"Page {page_num}: no text extracted — skipped")
            continue
        valid_chunks.append(text)

    return valid_chunks, warnings
```

---

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| `requirements.txt` + pip | `pyproject.toml` + uv lockfile | 2023-2025 | Reproducible environments, 10-100x faster installs, no more `pip freeze` drift |
| Fixed-size token chunking (512 tokens, no structure) | Structure-aware chunking at natural boundaries | 2024 | Better retrieval precision — semantically coherent chunks |
| PyPDF2 for PDF parsing | pymupdf4llm / pdfplumber | 2023-2024 | PyPDF2 deprecated; pymupdf4llm gives structured Markdown; pdfplumber handles table-heavy docs |
| xlrd for XLSX | openpyxl | 2020 (xlrd v2.0) | xlrd dropped XLSX support; openpyxl is the only maintained option |
| Scrapy / custom crawlers | crawl4ai for RAG use cases | 2024-2025 | RAG-optimized Markdown output, built-in depth/domain limits |
| chromadb 0.x API | chromadb 1.x PersistentClient | 2024 | `chromadb.Client()` is removed; must use `PersistentClient` or `EphemeralClient` |

**Deprecated/outdated:**
- `chromadb.Client()`: Removed in v1.x — use `chromadb.PersistentClient(path=...)` or `chromadb.EphemeralClient()`.
- `PyPDF2`: Deprecated; replaced by `pypdf` (passive) or `pymupdf4llm` (RAG-optimized).
- `xlrd` for XLSX: Dropped XLSX support in v2.0; use `openpyxl`.
- `chromadb.utils.embedding_functions.SentenceTransformerEmbeddingFunction`: Import path changed in v1.x — verify current import path at implementation time against installed version.

---

## Open Questions

1. **ChromaDB embedding function import path in v1.5.5**
   - What we know: The default embedding function uses `all-MiniLM-L6-v2` via sentence-transformers.
   - What's unclear: The exact import path for `SentenceTransformerEmbeddingFunction` has moved between minor versions. The omission (using ChromaDB's default, which is all-MiniLM-L6-v2) is the safer option for v1.
   - Recommendation: In Wave 0, let ChromaDB use its default embedding function (no explicit EF needed). Verify the import path if a custom EF is desired.

2. **crawl4ai Playwright bootstrap requirement on static-only path**
   - What we know: crawl4ai 0.8.0 uses Playwright as a dependency even when the static HTTP path is used.
   - What's unclear: Whether `playwright install` is required for the static HttpxHttpClient path on all platforms, or only when a browser is actually launched.
   - Recommendation: Include `playwright install chromium` in Wave 0 setup to avoid ambiguity. Test a static crawl in Wave 0 before building the full pipeline.

3. **Minimum success threshold for partial ingestion**
   - What we know: This is marked as Claude's discretion.
   - Recommendation: Use a document-size-contextual rule — for documents with fewer than 5 pages/sections, 0 valid chunks = FAILURE; for documents with 5+ pages/sections, fewer than 10% valid chunks = FAILURE with warning; otherwise PARTIAL with warnings.

4. **ChromaDB 1.5.5 `get()` scalability for INGEST-05 list view**
   - What we know: `collection.get(include=["metadatas"])` returns all metadata without vectors.
   - What's unclear: Performance at scale (1000+ documents, 50K+ chunks). For Phase 1 v1 use case (small corpus), this is acceptable. Phase 5 may need pagination.
   - Recommendation: Implement `list_documents()` with `collection.get(include=["metadatas"])` for v1. Add pagination note as a comment.

---

## Validation Architecture

> nyquist_validation is enabled in .planning/config.json.

### Test Framework

| Property | Value |
|----------|-------|
| Framework | pytest (latest) + pytest-asyncio (for crawl4ai async tests) |
| Config file | `pyproject.toml` `[tool.pytest.ini_options]` — Wave 0 |
| Quick run command | `pytest tests/ -x -q` |
| Full suite command | `pytest tests/ -v --tb=short` |

### Phase Requirements to Test Map

| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| INGEST-01 | PDF with text is parsed and chunks stored | unit | `pytest tests/test_pdf.py::test_digital_pdf_ingestion -x` | Wave 0 |
| INGEST-01 | Scanned PDF returns FAILURE with message | unit | `pytest tests/test_pdf.py::test_scanned_pdf_detection -x` | Wave 0 |
| INGEST-01 | Partial PDF parse emits warnings, not failure | unit | `pytest tests/test_pdf.py::test_partial_pdf_warnings -x` | Wave 0 |
| INGEST-02 | XLSX preserves header-prepend in each chunk | unit | `pytest tests/test_spreadsheet.py::test_xlsx_header_prepend -x` | Wave 0 |
| INGEST-02 | CSV row-by-row chunking with headers | unit | `pytest tests/test_spreadsheet.py::test_csv_row_chunking -x` | Wave 0 |
| INGEST-03 | DOCX paragraphs and tables extracted | unit | `pytest tests/test_docx.py::test_docx_paragraphs_and_tables -x` | Wave 0 |
| INGEST-04 | URL crawl respects depth=2 and domain boundary | integration | `pytest tests/test_web.py::test_bfs_depth_and_domain -x` | Wave 0 |
| INGEST-04 | Sparse-content page emits JS warning | unit | `pytest tests/test_web.py::test_sparse_page_warning -x` | Wave 0 |
| INGEST-05 | list_documents returns one row per doc_id | unit | `pytest tests/test_store.py::test_list_documents -x` | Wave 0 |
| INGEST-05 | delete_document removes all chunks for doc_id | unit | `pytest tests/test_store.py::test_delete_document -x` | Wave 0 |
| cross-cutting | Duplicate file replaces old chunks | unit | `pytest tests/test_store.py::test_duplicate_replace -x` | Wave 0 |
| cross-cutting | Quality gate discards short and garbled chunks | unit | `pytest tests/test_chunker.py::test_quality_gate -x` | Wave 0 |

### Sampling Rate

- **Per task commit:** `pytest tests/ -x -q`
- **Per wave merge:** `pytest tests/ -v --tb=short`
- **Phase gate:** Full suite green before `/gsd:verify-work`

### Wave 0 Gaps (all test files are new — greenfield project)

- [ ] `tests/conftest.py` — shared fixtures: `tmp_chroma_client`, sample PDF/XLSX/DOCX/CSV fixture files
- [ ] `tests/test_pdf.py` — covers INGEST-01
- [ ] `tests/test_spreadsheet.py` — covers INGEST-02
- [ ] `tests/test_docx.py` — covers INGEST-03
- [ ] `tests/test_web.py` — covers INGEST-04
- [ ] `tests/test_store.py` — covers INGEST-05 + duplicate handling
- [ ] `tests/test_chunker.py` — covers quality gate logic
- [ ] Framework install: `uv add --dev pytest pytest-asyncio`
- [ ] Playwright bootstrap: `playwright install chromium` — required for crawl4ai import

---

## Sources

### Primary (HIGH confidence)

- pymupdf4llm PyPI / readthedocs — version 1.27.2.1 confirmed, `to_markdown(page_chunks=True)` API confirmed, page chunk dict shape confirmed
- chromadb PyPI — version 1.5.5 confirmed; `PersistentClient` / `get_or_create_collection` / `delete(where=...)` patterns confirmed
- crawl4ai docs (docs.crawl4ai.com/core/deep-crawling/) — `BFSDeepCrawlStrategy(max_depth, include_external, max_pages)` parameters confirmed
- python-docx readthedocs — version 1.2.0 confirmed
- openpyxl readthedocs — version 3.1.5 confirmed
- pdfplumber GitHub/PyPI — version 0.11.9 confirmed

### Secondary (MEDIUM confidence)

- ChromaDB cookbook (cookbook.chromadb.dev) — metadata filtering patterns, HNSW immutability warning
- crawl4ai deep-crawling docs — BFSDeepCrawlStrategy vs DFSDeepCrawlStrategy comparison
- pyproject.toml / uv official docs — confirmed as current standard for Python project setup

### Tertiary (LOW confidence — flag for validation)

- crawl4ai Playwright bootstrap requirement on static-only path — inferred from dependency structure, not explicitly stated in docs; validate in Wave 0
- ChromaDB `SentenceTransformerEmbeddingFunction` import path in v1.5.5 — import path has shifted across minor versions; validate at implementation time

---

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH — all versions verified via PyPI as of 2026-03-14
- Architecture: HIGH — patterns follow official library docs and locked CONTEXT.md decisions
- Pitfalls: HIGH for ChromaDB metadata/HNSW (official docs), MEDIUM for crawl4ai Playwright bootstrap (inferred)

**Research date:** 2026-03-14
**Valid until:** 2026-04-14 (stable libraries; crawl4ai is faster-moving, recheck if >30 days)
