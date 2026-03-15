---
phase: 01-document-ingestion
verified: 2026-03-15T00:00:00Z
status: passed
score: 5/5 success criteria verified
re_verification: false
gaps: []
human_verification:
  - test: "Ingest a real-world 10-K annual report PDF (multi-page, table-heavy)"
    expected: "result.status == SUCCESS or PARTIAL, chunks_stored > 0, no silent failure"
    why_human: "Test suite uses synthetic PDFs; a real 10-K exercises pdfplumber fallback and complex layout handling that synthetic fixtures cannot replicate"
  - test: "Run ingest_url('https://example.com') against a live public URL with Playwright installed"
    expected: "result.status == SUCCESS, chunks_stored > 0, source_url populated in chunk metadata"
    why_human: "All web tests use mocked _crawl() — live network + Playwright binary integration cannot be verified programmatically without network access"
---

# Phase 1: Document Ingestion Verification Report

**Phase Goal:** Users can upload business documents of any standard format and trust that the indexed content is coherent and retrievable
**Verified:** 2026-03-15
**Status:** PASSED
**Re-verification:** No — initial verification

---

## Goal Achievement

### Observable Truths (from ROADMAP.md Success Criteria)

| # | Truth | Status | Evidence |
|---|-------|--------|----------|
| 1 | User can upload a PDF (including complex 10-K) and receive clear success or failure feedback — no silent ingestion | VERIFIED | `ingest_pdf()` returns `IngestResult` with SUCCESS/PARTIAL/FAILURE status; scanned-PDF detection returns FAILURE with locked error message; 3 passing tests in `test_pdf.py` |
| 2 | User can upload an XLSX or CSV file and the indexed content preserves row/column structure (not flattened text) | VERIFIED | Header-prepend format `"HEADERS: col1 \| col2\nROW: val1 \| val2"` verified in stored ChromaDB chunks; `test_xlsx_header_prepend` and `test_csv_row_chunking` both pass |
| 3 | User can upload a DOCX file and its content is indexed and retrievable | VERIFIED | `ingest_docx()` extracts paragraphs (512-token overlap chunks) + table rows (TABLE HEADERS/TABLE ROW format); `test_docx_paragraphs_and_tables` passes |
| 4 | User can provide a website URL and its crawled content is indexed as internal context | VERIFIED | `ingest_url_async()` via `ingest_url()` sync wrapper uses BFSDeepCrawlStrategy (depth 2, same-domain, 50-page cap); `ingest(path="https://...")` auto-routes via URL detection; 2 passing tests in `test_web.py` |
| 5 | User can view the list of ingested documents and remove individual entries | VERIFIED | `list_ingested_documents()` returns one dict per unique doc_id; `remove_document(doc_id)` deletes all chunks and returns count; returns `[]` and `0` respectively on empty/nonexistent — never raises; 9 passing integration tests in `test_manager.py` |

**Score:** 5/5 truths verified

---

### Required Artifacts

| Artifact | Provides | Status | Details |
|----------|----------|--------|---------|
| `pyproject.toml` | Project metadata, pinned deps, pytest/ruff config | VERIFIED | All required deps present: chromadb==1.5.5, pymupdf4llm==1.27.2.1, pdfplumber==0.11.9, python-docx==1.2.0, openpyxl==3.1.5, crawl4ai==0.8.0, tiktoken, pandas |
| `src/business_generator/config.py` | DB_PATH, chunking params, crawl params | VERIFIED | DB_PATH resolves to absolute path `/…/data/chroma_db` anchored to package root via `Path(__file__).resolve()`; all chunking and crawl constants present |
| `src/business_generator/ingestion/pipeline.py` | IngestResult dataclass, IngestStatus enum | VERIFIED | Both importable; SUCCESS/PARTIAL/FAILURE states; all fields present including `error: Optional[str]` |
| `src/business_generator/ingestion/chunker.py` | is_valid_chunk, token_count, non_ascii_ratio | VERIFIED | tiktoken cl100k_base initialized at module level; is_valid_chunk enforces 20-token minimum and 30% non-ASCII maximum; 5 tests pass |
| `src/business_generator/ingestion/store.py` | ChromaDB client, collection helpers, list/delete | VERIFIED | PersistentClient singleton; cosine distance confirmed via `col.metadata == {'hnsw:space': 'cosine'}`; build_metadata never produces None values (test confirms); 9 tests pass |
| `src/business_generator/ingestion/duplicate.py` | compute_doc_id (SHA-256), replace_if_exists, now_iso | VERIFIED | `compute_doc_id(b"hello") == compute_doc_id(b"hello")` deterministic; different inputs produce different IDs; replace_if_exists tested for idempotent deduplication |
| `src/business_generator/ingestion/parsers/pdf.py` | ingest_pdf() — SUCCESS/PARTIAL/FAILURE + pdfplumber fallback | VERIFIED | Scanned detection (total_words < 20), pdfplumber table fallback for sparse pages, partial parse on mixed-content PDFs; 3 tests pass |
| `src/business_generator/ingestion/parsers/spreadsheet.py` | ingest_xlsx(), ingest_csv() with header-prepend | VERIFIED | HEADERS:/ROW: format in every chunk; multi-sheet XLSX support; encoding-resilient CSV via pandas; 2 tests pass |
| `src/business_generator/ingestion/parsers/docx.py` | ingest_docx() — paragraphs + tables | VERIFIED | 512-token paragraph accumulator with 50-token overlap; TABLE HEADERS + TABLE ROW format; 1 test passes |
| `src/business_generator/ingestion/parsers/web.py` | ingest_url_async(), ingest_url() | VERIFIED | BFSDeepCrawlStrategy with max_depth=CRAWL_MAX_DEPTH, include_external=False, max_pages=CRAWL_MAX_PAGES; sparse-page JS detection at < 50 words; source_url metadata populated; _crawl isolated for testability; 2 tests pass |
| `src/business_generator/ingestion/manager.py` | ingest(), list_ingested_documents(), remove_document() | VERIFIED | Extension dispatch table routes .pdf/.xlsx/.csv/.docx to correct parsers; URL auto-detection (http/https prefix); unsupported extensions return FAILURE with "Unsupported file type"; 10 integration tests pass |
| `tests/conftest.py` | tmp_chroma_client fixture, internal_docs fixture, sample PDF fixtures | VERIFIED | EphemeralClient isolation fixed with uuid-named collections and reset() teardown; sample_pdf_path and scanned_pdf_path fixtures present |

---

### Key Link Verification

| From | To | Via | Status | Details |
|------|----|-----|--------|---------|
| `store.py` | `data/chroma_db` | `chromadb.PersistentClient(path=str(DB_PATH))` | WIRED | Singleton client; DB_PATH.mkdir called before client creation |
| `config.py` | DB_PATH constant | `Path(__file__).resolve().parent.parent.parent / 'data' / 'chroma_db'` | WIRED | Resolves to `/…/data/chroma_db` — independent of cwd |
| `pdf.py` | `store.py` | `store_chunks() + get_or_create_internal_docs_collection()` | WIRED | Both called in ingest_pdf(); replace_if_exists called before store_chunks |
| `pdf.py` | `duplicate.py` | `compute_doc_id() + replace_if_exists()` | WIRED | compute_doc_id called at entry; replace_if_exists called before store |
| `pdf.py` | `chunker.py` | `is_valid_chunk()` filtering each page chunk | WIRED | Called per page; discarded counter incremented on failure |
| `spreadsheet.py` | `store.py` | `store_chunks()` in `_ingest_from_chunks()` | WIRED | Both ingest_xlsx and ingest_csv route through _ingest_from_chunks which calls store_chunks |
| `docx.py` | `chunker.py` | `is_valid_chunk()` for paragraph and table chunks | WIRED | Called for every paragraph block and table row |
| `web.py` | `crawl4ai BFSDeepCrawlStrategy` | `BFSDeepCrawlStrategy(max_depth=…, include_external=False, max_pages=…)` | WIRED | Imported inside `_crawl()` coroutine with ImportError catch |
| `web.py` | `store.py` | `store_chunks() with source_url in metadata` | WIRED | build_metadata called with `source_url=url` (page-level URL) |
| `manager.py` | `parsers/pdf.py` | `_ingest_pdf()` dispatches to `ingest_pdf()` | WIRED | Lazy import inside _ingest_pdf(); globals() lookup from dispatch table |
| `manager.py` | `store.py` | `list_documents() and delete_document()` | WIRED | Both called in list_ingested_documents() and remove_document() respectively |

---

### Requirements Coverage

| Requirement | Source Plan | Description | Status | Evidence |
|-------------|------------|-------------|--------|----------|
| INGEST-01 | 01-02-PLAN.md | PDF ingestion with clear success/failure feedback | SATISFIED | ingest_pdf() returns IngestResult for all cases; scanned-PDF rejection with exact message; pdfplumber table fallback for 10-K |
| INGEST-02 | 01-03-PLAN.md | XLSX/CSV row/column structure preserved in indexed content | SATISFIED | HEADERS:/ROW: format verified in stored chunks; test asserts every chunk contains column names |
| INGEST-03 | 01-03-PLAN.md | DOCX ingestion — paragraphs and tables indexed | SATISFIED | Paragraph accumulation with overlap; table rows with header context; table cell content verified in stored chunks |
| INGEST-04 | 01-04-PLAN.md | Website URL crawling into internal context | SATISFIED | BFS depth-2 same-domain crawl; sparse-page JS detection; source_url metadata in chunks |
| INGEST-05 | 01-05-PLAN.md | Document list view and individual removal | SATISFIED | list_ingested_documents() and remove_document() tested for all parser types; remove returns 0 on nonexistent without raising |

---

### Anti-Patterns Found

| File | Line | Pattern | Severity | Impact |
|------|------|---------|----------|--------|
| — | — | None found | — | — |

No TODO, FIXME, placeholder comments, return null/empty stubs, or console-log-only implementations found across all ingestion source files.

---

### Test Suite Results

Full suite: **31 passed, 0 failed, 0 errors** (10.19s)

| Test File | Tests | Result |
|-----------|-------|--------|
| test_chunker.py | 5 | All pass |
| test_store.py | 9 | All pass |
| test_pdf.py | 3 | All pass |
| test_spreadsheet.py | 2 | All pass |
| test_docx.py | 1 | All pass |
| test_web.py | 2 | All pass |
| test_manager.py | 9 | All pass |

Note: The plan's success criteria stated 29 tests total; 31 were delivered (2 extra tests in test_store.py: `test_delete_nonexistent_document_returns_zero` and `test_metadata_has_no_none_values`). This is an improvement over the baseline.

---

### Human Verification Required

#### 1. Real 10-K Annual Report PDF

**Test:** Ingest an actual SEC 10-K filing PDF (e.g. a multi-hundred-page AAPL or MSFT 10-K)
**Expected:** result.status == SUCCESS or PARTIAL; chunks_stored > 0; result.error is None; pdfplumber table fallback triggered for financial table pages
**Why human:** Test suite uses synthetic 2-3 page PDFs with known content. Real 10-K PDFs exercise: pdfplumber fallback on table-dense pages, scanned-detection boundary conditions, 10%+ page validity threshold on large documents, and embedded font/encoding edge cases.

#### 2. Live Web Crawl with Playwright

**Test:** `ingest(path="https://python.org")` or any real URL with Playwright browser installed
**Expected:** result.status == SUCCESS; chunks_stored > 0; source_url populated with actual page URLs; external domain links not stored
**Why human:** All `test_web.py` tests mock `_crawl()` via `AsyncMock`. The BFSDeepCrawlStrategy domain filtering and Playwright browser integration cannot be verified without a live network call. Playwright install status was not checked.

---

### Infrastructure Notes

Two non-blocking deviations from original plans were correctly handled during implementation:

1. **ChromaDB EphemeralClient shared state (01-03):** `chromadb==1.5.5` EphemeralClient shares global in-memory state across instances. Fixed in `conftest.py` with uuid-named collections per test and `client.reset()` on teardown. All store tests now reliably isolated.

2. **onnxruntime platform compatibility (01-03):** `chromadb==1.5.5` pulled in `onnxruntime==1.24.3` which only supports macOS 14+ ARM. Fixed by pinning `onnxruntime==1.23.2` in pyproject.toml for macOS x86_64 compatibility.

Both are correctly resolved — neither is a blocker.

---

### Gaps Summary

No gaps. All 5 success criteria are met by substantive, wired implementations. The test suite passes cleanly with 31 tests. The two human-verification items are integration concerns (real-world PDFs, live web crawl) that cannot be verified programmatically — they do not constitute blocking gaps.

**Phase 1 goal is fully achieved:** Users can upload documents of all four supported formats (PDF, XLSX/CSV, DOCX, URL) and trust that indexed content is coherent and retrievable. The manager API provides a clean single-entry-point interface ready for Phase 7 (dashboard) and Phase 8 (SDK) consumption.

---

_Verified: 2026-03-15_
_Verifier: Claude (gsd-verifier)_
