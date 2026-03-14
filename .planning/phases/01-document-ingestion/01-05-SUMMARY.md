---
phase: 01-document-ingestion
plan: 05
subsystem: ingestion
tags: [chromadb, dispatcher, manager, pdf, xlsx, csv, docx, web, python]

# Dependency graph
requires:
  - phase: 01-document-ingestion/01-01
    provides: "IngestResult/IngestStatus contracts, store_chunks, list_documents, delete_document, get_or_create_internal_docs_collection"
  - phase: 01-document-ingestion/01-02
    provides: "ingest_pdf() — PDF parser with pymupdf4llm and pdfplumber table fallback"
  - phase: 01-document-ingestion/01-03
    provides: "ingest_xlsx(), ingest_csv(), ingest_docx() — spreadsheet and DOCX parsers"
  - phase: 01-document-ingestion/01-04
    provides: "ingest_url() — web crawler with crawl4ai BFS"
provides:
  - "ingest(path, url) — single public dispatcher routing by file extension or URL scheme"
  - "list_ingested_documents() — returns one summary dict per unique doc_id from ChromaDB"
  - "remove_document(doc_id) — deletes all chunks for a doc_id, returns count, safe on nonexistent"
affects:
  - "Phase 7 (dashboard) — upload handler calls ingest()"
  - "Phase 8 (SDK) — SDK ingest() method calls this manager"

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "Extension dispatch table: dict mapping .ext -> private handler name; globals()[handler_name] call — extend here for future parsers"
    - "URL auto-detection: if path arg starts with http(s):// it is routed to ingest_url, no separate url= kwarg required"
    - "Lazy imports: parser imports inside private handlers avoid circular dependencies and reduce startup cost"

key-files:
  created:
    - "src/business_generator/ingestion/manager.py — public API: ingest(), list_ingested_documents(), remove_document()"
    - "tests/test_manager.py — integration tests for full ingest → list → remove lifecycle"
  modified: []

key-decisions:
  - "Extension dispatch table (_EXTENSION_DISPATCH) maps suffix to private handler name string; globals() lookup keeps the pattern extensible without if/elif chains"
  - "URL convenience routing: ingest(path='https://...') auto-redirects to ingest_url — callers do not need to know which kwarg to use"
  - "manager.py is thin — no business logic, only routing and collection management — keeps parsers testable in isolation"
  - "list_ingested_documents() calls the persistent store directly (not EphemeralClient) — integration tests use clean_collection autouse fixture to isolate state"

patterns-established:
  - "Manager-as-thin-dispatcher: manager.py routes to parsers, parsers own their logic — Phase 7/8 should only call manager functions"
  - "clean_collection autouse fixture: clears all docs before and after each test — prevents cross-test pollution in integration tests against persistent ChromaDB"

requirements-completed: [INGEST-05]

# Metrics
duration: 4min
completed: 2026-03-14
---

# Phase 1 Plan 05: Ingestion Manager Summary

**Single ingest() dispatcher with extension-table routing and document management API (list/remove) wiring all four parsers behind one clean interface**

## Performance

- **Duration:** 4 min
- **Started:** 2026-03-14T20:59:28Z
- **Completed:** 2026-03-14T21:03:30Z
- **Tasks:** 1
- **Files modified:** 2

## Accomplishments
- manager.py: extension dispatch table routes .pdf/.xlsx/.xls/.csv/.docx/.doc to the correct parser; URL strings auto-routed to ingest_url
- Unsupported extensions return IngestResult(status=FAILURE) without raising — callers never need a try/except on ingest()
- list_ingested_documents() returns empty list when no docs ingested — never raises, never returns None
- remove_document(doc_id) returns chunk count deleted; returns 0 and does not raise for nonexistent doc_id
- 10 integration tests covering: empty list, all 4 parser types, remove lifecycle, nonexistent remove, unsupported extension, multi-doc listing, URL-as-path convenience
- Full suite: 31 tests, all passing (21 prior + 10 new)

## Task Commits

Each task was committed atomically:

1. **Task 1 RED: Failing tests for manager API** - `2029a4c` (test)
2. **Task 1 GREEN: Implement manager.py** - `1253a1a` (feat)

_Note: TDD tasks committed as RED then GREEN per TDD execution flow_

## Files Created/Modified
- `src/business_generator/ingestion/manager.py` — public API dispatcher: ingest(), list_ingested_documents(), remove_document()
- `tests/test_manager.py` — 10 integration tests covering full ingest → list → remove lifecycle for all parser types

## Decisions Made
- Extension dispatch table (_EXTENSION_DISPATCH) uses string handler names looked up via globals() — keeps dispatch table declarative and easy to extend in future phases without if/elif chains
- URL convenience routing (ingest(path="https://...") redirects to ingest_url) — callers in Phase 7 dashboard and Phase 8 SDK do not need to handle URL vs path separately
- Lazy imports inside private handlers (_ingest_pdf, _ingest_xlsx, etc.) avoid circular imports and reduce startup time when only a subset of parsers is used

## Deviations from Plan

None - plan executed exactly as written. Implementation matches the action spec verbatim.

## Issues Encountered
None.

## User Setup Required
None - no external service configuration required.

## Next Phase Readiness
- Phase 1 (Document Ingestion) complete: all 5 plans delivered, all INGEST-01 through INGEST-05 requirements satisfied
- Phase 7 (dashboard upload handler) and Phase 8 (SDK ingest method) can import from `business_generator.ingestion.manager` without modification
- ChromaDB collection uses cosine distance (confirmed: hnsw:space=cosine) — Phase 5 score fusion is unblocked
- All parsers tested through manager integration tests — regression coverage in place

---
*Phase: 01-document-ingestion*
*Completed: 2026-03-14*
