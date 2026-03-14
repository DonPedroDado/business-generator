---
phase: 01-document-ingestion
plan: 02
subsystem: ingestion
tags: [pymupdf4llm, pdfplumber, chromadb, pdf, fitz, pytest]

# Dependency graph
requires:
  - phase: 01-document-ingestion/01-01
    provides: IngestResult, IngestStatus, store_chunks, build_metadata, compute_doc_id, replace_if_exists, is_valid_chunk

provides:
  - "ingest_pdf(path, filename) -> IngestResult in parsers/pdf.py"
  - "Scanned PDF detection via word count threshold (< 20 words = FAILURE)"
  - "pdfplumber table fallback for sparse pages (table-heavy financial PDFs)"
  - "Page-level chunking with PARTIAL status for mixed-content PDFs"
  - "Password-protected PDF detection and FAILURE with descriptive message"
  - "sample_pdf_path and scanned_pdf_path conftest fixtures using fitz"

affects:
  - "Any phase calling ingest_pdf for PDF document processing"
  - "Phase 5+ blend pipeline that reads from internal_docs ChromaDB collection"

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "insert_textbox over insert_text for fitz PDF test fixture creation — insert_text clips at page margin, insert_textbox wraps"
    - "Page-level chunks (no within-page splitting) as natural PDF boundary in v1"
    - "Overlap not applied between page-level PDF chunks (overlap is for paragraph-level content)"
    - "pdfplumber table fallback triggered when pymupdf4llm yields < 20 tokens on a page"

key-files:
  created: []
  modified:
    - src/business_generator/ingestion/parsers/pdf.py
    - tests/test_pdf.py
    - tests/conftest.py

key-decisions:
  - "fitz.insert_textbox used in PDF test fixtures (not insert_text) — insert_text clips long strings at right margin causing false scanned-image detection"
  - "Scanned PDF threshold: total word count < 20 across all pages triggers FAILURE with locked error message"
  - "Minimum success threshold: 1-4 page docs with 0 valid chunks = FAILURE; 5+ page docs with < 10% valid chunks = FAILURE"

patterns-established:
  - "PDF conftest fixtures: always use insert_textbox with explicit Rect to ensure text is visible to pymupdf4llm"

requirements-completed: [INGEST-01]

# Metrics
duration: 2min
completed: 2026-03-14
---

# Phase 1 Plan 02: PDF Ingestion Summary

**PDF ingestion via pymupdf4llm with scanned-image detection, pdfplumber table fallback, and page-level PARTIAL/FAILURE status — all 3 tests green, 21 total tests passing**

## Performance

- **Duration:** 2 min
- **Started:** 2026-03-14T20:55:10Z
- **Completed:** 2026-03-14T20:57:19Z
- **Tasks:** 1 (TDD GREEN phase)
- **Files modified:** 3

## Accomplishments

- Replaced xfail stubs in test_pdf.py with real tests: digital PDF ingestion (SUCCESS), scanned PDF detection (FAILURE with exact OCR message), partial parse (PARTIAL with non-empty warnings)
- Added sample_pdf_path and scanned_pdf_path fixtures to conftest.py using PyMuPDF fitz
- Confirmed pdf.py implementation (committed in RED phase) is fully correct — all 3 PDF tests and full 21-test suite pass

## Task Commits

Each task was committed atomically:

1. **Task 1: PDF parser — digital, scanned detection, partial parse (GREEN)** - `04ee2e6` (feat)

**Plan metadata:** (docs commit follows)

_Note: RED phase commit was ff6e624 (previously committed xfail stubs); this is the GREEN phase._

## Files Created/Modified

- `tests/test_pdf.py` - Real tests for digital PDF, scanned PDF, and partial-parse PDF scenarios
- `tests/conftest.py` - Added sample_pdf_path and scanned_pdf_path fixtures using fitz.insert_textbox
- `src/business_generator/ingestion/parsers/pdf.py` - Implementation was already committed in RED phase; no logic changes needed

## Decisions Made

- Used `fitz.insert_textbox` (not `fitz.insert_text`) for PDF test fixtures — insert_text clips text at the right page margin, resulting in only the first line of a long string being stored. pymupdf4llm then finds < 20 total words and falsely classifies the PDF as scanned. insert_textbox with an explicit Rect wraps text within bounds.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] Fixed fitz test fixture text clipping causing false scanned-PDF detection**
- **Found during:** Task 1 (GREEN phase — running tests)
- **Issue:** Plan specified `insert_text((50, 50), long_string)` for PDF fixture creation. fitz `insert_text` does not wrap text — long strings are clipped at the right margin of the page, leaving only the first line (e.g. "Annual Revenue Report 2025") visible. pymupdf4llm extracted only 7 total words across 2 pages (threshold is 20), triggering the scanned-image FAILURE branch.
- **Fix:** Replaced `insert_text` with `insert_textbox(fitz.Rect(50, 50, 545, 750), ...)` in conftest fixtures and in `test_partial_pdf_warnings`. This wraps the text within the bounding box so pymupdf4llm extracts the full content.
- **Files modified:** tests/conftest.py, tests/test_pdf.py
- **Verification:** All 3 PDF tests pass; full suite 21/21 green
- **Committed in:** 04ee2e6 (Task 1 commit)

---

**Total deviations:** 1 auto-fixed (Rule 1 — bug in fixture approach)
**Impact on plan:** Necessary correctness fix for test fixtures. The pdf.py implementation was correct as written; only the fixture text-insertion approach needed updating. No scope creep.

## Issues Encountered

None beyond the auto-fixed fixture bug above.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- PDF ingestion complete and tested; `ingest_pdf()` is the public entry point from parsers/pdf.py
- ChromaDB internal_docs collection receives PDF chunks with full metadata schema
- Duplicate re-ingestion handled via replace_if_exists at ingest start
- Ready for Phase 1 plan 03 (DOCX) and plan 04 (spreadsheet/web), which follow the same parser pattern

## Self-Check: PASSED

- SUMMARY.md: FOUND at .planning/phases/01-document-ingestion/01-02-SUMMARY.md
- Task commit 04ee2e6: FOUND in git log

---
*Phase: 01-document-ingestion*
*Completed: 2026-03-14*
