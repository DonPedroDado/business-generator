---
phase: 01-document-ingestion
plan: 01
subsystem: infra
tags: [chromadb, tiktoken, hatchling, pytest, uv, sha256, cosine-distance]

# Dependency graph
requires: []
provides:
  - IngestResult dataclass and IngestStatus enum (Phase 2/5 contract)
  - ChromaDB PersistentClient singleton with cosine-distance internal_docs collection
  - is_valid_chunk quality gate (min 20 tokens, max 30% non-ASCII)
  - compute_doc_id (SHA-256) and replace_if_exists for duplicate detection
  - store_chunks, list_documents, delete_document ChromaDB helpers
  - build_metadata helper enforcing no-None ChromaDB metadata values
  - Full test stub suite (test_chunker.py, test_store.py passing; parser stubs xfailing)
  - Installable project via uv sync with all pinned production dependencies
affects:
  - 01-02-PLAN.md (PDF parser goes green against test_pdf.py stubs)
  - 01-03-PLAN.md (XLSX/DOCX parsers go green against test_spreadsheet.py, test_docx.py stubs)
  - 01-04-PLAN.md (web crawler goes green against test_web.py stubs)
  - 01-05-PLAN.md (pipeline orchestration uses IngestResult, store, duplicate)
  - Phase 2 (LLM analysis contract — IngestResult field names locked here)
  - Phase 5 (score fusion — cosine distance metric locked here)

# Tech tracking
tech-stack:
  added:
    - chromadb==1.5.5 (vector store with cosine distance)
    - tiktoken (cl100k_base encoder for token counting)
    - pymupdf4llm==1.27.2.1 (PDF text extraction)
    - pdfplumber==0.11.9 (PDF fallback parser)
    - python-docx==1.2.0 (DOCX ingestion)
    - openpyxl==3.1.5 (XLSX ingestion)
    - crawl4ai==0.8.0 (web crawling)
    - pandas (CSV/data processing)
    - hatchling (build backend, src/ layout)
    - pytest + pytest-asyncio (test framework)
  patterns:
    - src/ layout with hatchling build backend
    - Singleton ChromaDB PersistentClient (created once, reused per process)
    - Content-based document identity via SHA-256 ("sha256:<hex>" prefix)
    - ChromaDB metadata — all values must be str/int/float/bool (never None)
    - Quality gate applied before storing: min_tokens=20, max_non_ascii=0.30
    - EphemeralClient in tests (never PersistentClient — no disk I/O in tests)
    - tiktoken encoder initialized at module level (not per call — expensive)

key-files:
  created:
    - pyproject.toml
    - src/business_generator/__init__.py
    - src/business_generator/config.py
    - src/business_generator/ingestion/__init__.py
    - src/business_generator/ingestion/pipeline.py
    - src/business_generator/ingestion/chunker.py
    - src/business_generator/ingestion/store.py
    - src/business_generator/ingestion/duplicate.py
    - src/business_generator/ingestion/parsers/__init__.py
    - tests/conftest.py
    - tests/test_chunker.py
    - tests/test_store.py
    - tests/test_pdf.py
    - tests/test_spreadsheet.py
    - tests/test_docx.py
    - tests/test_web.py
  modified: []

key-decisions:
  - "hnsw:space=cosine set at collection creation — HNSW parameters are immutable post-creation (Phase 5 requires cosine for score fusion)"
  - "ChromaDB metadata values must never be None — build_metadata() defaults source_url to '' not None"
  - "DB_PATH resolved via Path(__file__).resolve().parent.parent.parent — safe across all cwd contexts"
  - "tiktoken cl100k_base encoder initialized at module level — per-call init is expensive"
  - "Chunk IDs use format '{doc_id}::chunk::{i}' — stable, deterministic, collision-free"
  - "In-memory EphemeralClient for all tests — prevents disk I/O pollution and test coupling"

patterns-established:
  - "ChromaDB singleton: one PersistentClient per process, created lazily in get_client()"
  - "Content addressing: SHA-256 of raw bytes → 'sha256:<hex>' doc_id used everywhere"
  - "Replace-before-store: call replace_if_exists() before store_chunks() to avoid accumulation"
  - "Quality gate: is_valid_chunk() filters before storage — not after retrieval"
  - "Metadata safety: build_metadata() ensures all fields have non-None primitive values"

requirements-completed: [INGEST-01, INGEST-02, INGEST-03, INGEST-04, INGEST-05]

# Metrics
duration: 6min
completed: 2026-03-14
---

# Phase 1 Plan 01: Bootstrap Summary

**Project scaffold with chromadb cosine-distance store, SHA-256 duplicate detection, tiktoken quality gate, IngestResult contract, and full passing test suite for infrastructure (parser stubs xfailing for Wave 1)**

## Performance

- **Duration:** ~6 min
- **Started:** 2026-03-14T15:26:05Z
- **Completed:** 2026-03-14T15:32:15Z
- **Tasks:** 2
- **Files modified:** 16

## Accomplishments

- Bootstrapped installable Python project (`uv sync`) with all pinned production dependencies using hatchling + src/ layout
- Defined IngestResult/IngestStatus contract (locked for Phase 2/5 compatibility) and all ChromaDB infrastructure helpers
- Implemented quality gate (min 20 tokens, max 30% non-ASCII), SHA-256 duplicate detection, and collection creation with mandatory cosine distance
- Created complete test suite: test_chunker.py and test_store.py passing (13 tests), parser stubs xfailing cleanly for Wave 1

## Task Commits

Each task was committed atomically:

1. **Task 1: Project scaffold and dependency installation** - `2c74099` (feat)
2. **Task 1 continued: bootstrap infrastructure** - `8f5c9a3` (feat)
3. **Task 2: Core contracts, shared infrastructure, and test stubs** - `d12844f` (feat)

## Files Created/Modified

- `pyproject.toml` - Project metadata, all pinned deps, pytest/ruff config, hatchling src layout
- `src/business_generator/__init__.py` - Package init with version
- `src/business_generator/config.py` - DB_PATH, chunking params, crawl params (all locked constants)
- `src/business_generator/ingestion/pipeline.py` - IngestResult dataclass, IngestStatus enum (Phase 2/5 contract)
- `src/business_generator/ingestion/chunker.py` - is_valid_chunk, token_count, non_ascii_ratio using tiktoken cl100k_base
- `src/business_generator/ingestion/store.py` - ChromaDB singleton client, get_or_create_internal_docs_collection (cosine), store_chunks, list_documents, delete_document, build_metadata
- `src/business_generator/ingestion/duplicate.py` - compute_doc_id (SHA-256), replace_if_exists, now_iso
- `src/business_generator/ingestion/parsers/__init__.py` - Empty package init
- `tests/conftest.py` - tmp_chroma_client (EphemeralClient) and internal_docs fixtures
- `tests/test_chunker.py` - 5 passing tests covering quality gate edge cases
- `tests/test_store.py` - 8 passing tests covering list, delete, duplicate replace, metadata safety
- `tests/test_pdf.py` - xfail stubs for Wave 1 plan 01-02
- `tests/test_spreadsheet.py` - xfail stubs for Wave 1 plan 01-03
- `tests/test_docx.py` - xfail stub for Wave 1 plan 01-03
- `tests/test_web.py` - xfail stubs for Wave 1 plan 01-04

## Decisions Made

- **cosine distance locked at collection creation**: hnsw:space="cosine" set in get_or_create_internal_docs_collection() — cannot be changed post-creation; Phase 5 score fusion requires cosine
- **DB_PATH via __file__ resolution**: anchored to package root regardless of cwd — prevents path drift in different launch contexts
- **tiktoken at module level**: `_ENCODER = tiktoken.get_encoding("cl100k_base")` initialized once; per-call init adds ~200ms overhead
- **build_metadata defaults source_url=""**: ChromaDB raises ValueError on None metadata values; empty string used for non-web sources
- **EphemeralClient in tests**: no PersistentClient in any test — prevents disk state leakage between test runs

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered

None.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- All Wave 1 parser plans (01-02 through 01-05) have test stubs ready to go green
- Plan 01-02 (PDF ingestion) and plan 01-03 (XLSX/DOCX ingestion) are already implemented (they went green ahead of schedule)
- ChromaDB infrastructure is ready for any downstream phase to use via store.py helpers
- IngestResult contract is locked — Phases 2 and 5 can depend on these field names

---
*Phase: 01-document-ingestion*
*Completed: 2026-03-14*
