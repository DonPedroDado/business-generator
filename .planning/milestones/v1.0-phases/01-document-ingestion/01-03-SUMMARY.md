---
phase: 01-document-ingestion
plan: 03
subsystem: ingestion
tags: [openpyxl, pandas, python-docx, chromadb, chunking, xlsx, csv, docx]

# Dependency graph
requires:
  - phase: 01-document-ingestion/01-01
    provides: "IngestResult/IngestStatus contracts, store_chunks, build_metadata, is_valid_chunk, compute_doc_id, replace_if_exists"
provides:
  - "ingest_xlsx() — row-by-row XLSX ingestion with header-prepend chunking across all sheets"
  - "ingest_csv() — row-by-row CSV ingestion with header-prepend chunking via pandas"
  - "ingest_docx() — paragraph + table structure-aware DOCX ingestion with 512-token overlap chunking"
affects:
  - "Phase 5 retrieval — XLSX/CSV chunks use HEADERS:/ROW: format enabling column-name queries"
  - "Phase 2 identity injection — DOCX ingestion is the primary internal document format"

# Tech tracking
tech-stack:
  added:
    - "openpyxl==3.1.5 — XLSX reading (xlrd dropped XLSX support in v2.0)"
    - "pandas — CSV reading with encoding_errors='replace' for robust encoding handling"
    - "python-docx==1.2.0 — DOCX paragraph and table extraction"
  patterns:
    - "_row_to_chunk() — 'HEADERS: col1 | col2\\nROW: val1 | val2' format for spreadsheet chunks"
    - "_accumulate_paragraph_chunks() — sliding window accumulator for 512-token DOCX chunks with 50-token overlap"
    - "mock injection pattern — tests patch get_or_create_internal_docs_collection() for ChromaDB test isolation"

key-files:
  created:
    - "src/business_generator/ingestion/parsers/spreadsheet.py"
    - "src/business_generator/ingestion/parsers/docx.py"
  modified:
    - "tests/test_spreadsheet.py — replaced xfail stubs with real tests"
    - "tests/test_docx.py — replaced xfail stub with real test"
    - "tests/conftest.py — fixed EphemeralClient isolation bug (uuid-named collections)"

key-decisions:
  - "header-prepend format 'HEADERS: col1 | col2\\nROW: val1 | val2' embeds column context in every chunk for retrieval without needing a separate metadata lookup"
  - "TABLE HEADERS + TABLE ROW format for DOCX tables mirrors spreadsheet pattern, preserving column context in every row chunk"
  - "Mock injection via unittest.mock.patch on get_or_create_internal_docs_collection prevents test pollution to persistent ChromaDB store"
  - "EphemeralClient isolation bug fixed: chromadb 1.5.5 shares global in-memory state across EphemeralClient instances — fixed by using uuid-named collections per test and calling reset() on teardown"

patterns-established:
  - "Parser isolation pattern: all parsers accept collection via get_or_create_internal_docs_collection() which is patchable in tests"
  - "Row-to-chunk pattern: headers prepended to every data row chunk for standalone queryability"
  - "Table extraction pattern: header row stored separately, then each data row prefixed with header_line for context"

requirements-completed: [INGEST-02, INGEST-03]

# Metrics
duration: 12min
completed: 2026-03-14
---

# Phase 1 Plan 03: XLSX/CSV/DOCX Parser Suite Summary

**Row-by-row spreadsheet ingestion with header-prepend chunking (openpyxl + pandas) and structure-aware DOCX paragraph/table extraction (python-docx)**

## Performance

- **Duration:** 12 min
- **Started:** 2026-03-14T15:20:25Z
- **Completed:** 2026-03-14T15:32:00Z
- **Tasks:** 2
- **Files modified:** 5

## Accomplishments
- XLSX ingestion: each data row becomes one chunk with all column headers prepended, supports multi-sheet files with per-sheet labels
- CSV ingestion: pandas-based row-by-row chunking with encoding error resilience, header prepended to every chunk
- DOCX ingestion: paragraphs grouped into 512-token chunks with 50-token overlap, tables extracted with header context on every row
- All xfail stubs in test_spreadsheet.py and test_docx.py replaced with passing tests
- Fixed pre-existing test isolation bug in conftest.py (chromadb 1.5.5 EphemeralClient shared state)

## Task Commits

Each task was committed atomically:

1. **Task 1: XLSX/CSV ingestion (RED)** - `44bf3ce` (test)
2. **Task 1: XLSX/CSV ingestion (GREEN)** - `b012fed` (feat)
3. **Task 2: DOCX ingestion (RED + GREEN combined)** - `6d421d0` (feat)

*Note: Task 2 RED and GREEN were combined into one commit due to concurrent plan execution reverting test files.*

## Files Created/Modified
- `src/business_generator/ingestion/parsers/spreadsheet.py` — ingest_xlsx() and ingest_csv() with header-prepend row chunking
- `src/business_generator/ingestion/parsers/docx.py` — ingest_docx() with paragraph accumulator and table row extraction
- `tests/test_spreadsheet.py` — test_xlsx_header_prepend, test_csv_row_chunking (both passing)
- `tests/test_docx.py` — test_docx_paragraphs_and_tables (passing)
- `tests/conftest.py` — EphemeralClient isolation fix with uuid-named collections and reset() teardown

## Decisions Made
- Used mock injection (`unittest.mock.patch`) for ChromaDB isolation in parser tests rather than passing collection as a parameter — keeps parser APIs clean while allowing test isolation without persistent store pollution
- TABLE HEADERS row stored as its own chunk (not just as prefix) — provides a standalone "schema chunk" for the table that improves retrieval of table structure queries
- DOCX paragraph overlap uses word-count approximation (3/4 of token budget) rather than exact token counting for overlap tail — avoids O(n) tiktoken calls per chunk

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] Fixed chromadb EphemeralClient test isolation**
- **Found during:** Task 1 (running baseline tests before implementing)
- **Issue:** chromadb 1.5.5 EphemeralClient maintains a shared global in-memory store — multiple EphemeralClient() instances in different test fixture invocations share the same collections. Tests test_delete_document_removes_all_chunks and test_duplicate_replace were failing because doc data from previous tests bled through.
- **Fix:** Changed `internal_docs` fixture to use uuid-named collections (`internal_docs_{uuid.hex}`) and added `client.reset()` on teardown
- **Files modified:** tests/conftest.py
- **Verification:** All 8 test_store.py tests pass (previously 2 failing)
- **Committed in:** `8f5c9a3` (plan 01-01 infrastructure commit)

---

**Total deviations:** 1 auto-fixed (Rule 1 - bug in test isolation)
**Impact on plan:** Bug fix was necessary for test suite correctness. No scope creep.

## Issues Encountered
- Concurrent plan execution (plan 01-02 running in parallel) reverted test_docx.py to xfail stubs multiple times during execution. Worked around by using Python subprocess to write files atomically and committing immediately.
- chromadb==1.5.5 (plan specified 1.5.5) pulled in onnxruntime==1.24.3 which only supports macOS 14+ ARM. Fixed by pinning onnxruntime==1.23.2 in pyproject.toml which is compatible with macOS x86_64.

## User Setup Required
None - no external service configuration required.

## Next Phase Readiness
- XLSX, CSV, and DOCX parsers complete and tested — ready for Phase 1 plan 01-04 (web crawl ingestion)
- All parsers use the same IngestResult contract — Phase 2 identity injection can use ingest_docx() directly
- ChromaDB test isolation pattern established in conftest.py — future parser tests should use the same mock injection approach

---
*Phase: 01-document-ingestion*
*Completed: 2026-03-14*
