---
phase: 07-web-dashboard
plan: "02"
subsystem: ui
tags: [streamlit, file-upload, ingestion, tdd, sidebar]

# Dependency graph
requires:
  - phase: 07-01-web-dashboard-scaffold
    provides: dashboard/app.py scaffold with try/except ImportError for sidebar module
  - phase: 01-document-ingestion
    provides: ingest(), list_ingested_documents(), remove_document() from ingestion/manager.py; IngestResult/IngestStatus from pipeline.py
provides:
  - render_docs_section() — Streamlit sidebar document upload UI with per-file st.status indicators
  - _translate_error() — maps raw ingest error strings to plain-language user messages
  - tests/test_upload_handler.py — 7 TDD unit tests for _translate_error (all passing)
affects:
  - 07-03-analysis-panel
  - 07-04-pipeline-integration
  - 07-05-history-panel

# Tech tracking
tech-stack:
  added: []
  patterns:
    - TDD _translate_error: keyword matching (case-insensitive) with explicit None guard
    - tempfile.NamedTemporaryFile with finally-block cleanup for uploaded bytes
    - st.session_state.setdefault("ingested_files", {}) for upload tracking across reruns
    - Dual key fallback: doc.get("chunks_count", doc.get("total_chunks", "?")) for dict schema resilience

key-files:
  created:
    - src/business_generator/dashboard/sidebar.py
    - tests/test_upload_handler.py (expanded from Wave 0 stub)
  modified: []

key-decisions:
  - "_translate_error() uses case-insensitive substring matching — no regex needed for 4 patterns; returns raw string for unrecognised errors (not 'Unknown error')"
  - "render_docs_section() uses doc.get('chunks_count', doc.get('total_chunks', '?')) — list_ingested_documents() returns 'total_chunks' not 'chunks_count' as stated in plan"
  - "tempfile suffix taken from os.path.splitext(uf.name)[1] — preserves correct extension so ingest() dispatcher works correctly via _EXTENSION_DISPATCH table"
  - "render_docs_section() implemented fully in Task 1 GREEN commit alongside _translate_error — no separate stub needed since both fit atomic TDD cycle"

patterns-established:
  - "Error translation: None -> sentinel message; empty string -> empty string (not sentinel); keyword match -> specific message; fallthrough -> raw string"
  - "Upload loop: st.status context manager wraps tempfile create + ingest() + session_state update; finally always deletes tempfile"

requirements-completed:
  - DASH-02

# Metrics
duration: 3min
completed: 2026-03-16
---

# Phase 7 Plan 02: Upload Panel Summary

**Streamlit sidebar document upload panel with per-file st.status indicators, plain-language error translation via _translate_error(), and ingested-documents list with Remove buttons**

## Performance

- **Duration:** 3 min
- **Started:** 2026-03-16T13:04:04Z
- **Completed:** 2026-03-16T13:07:07Z
- **Tasks:** 2 completed
- **Files modified:** 2 files (1 created, 1 expanded)

## Accomplishments

- _translate_error() covers 7 error patterns (None, scanned, word count, unsupported file type, permission, unrecognized, empty) — 7 TDD tests all passing
- render_docs_section() fully implemented with per-file st.status (SUCCESS/PARTIAL/FAILURE), session_state tracking, and Remove buttons with st.rerun()
- No asyncpraw import in sidebar.py — event loop isolation preserved
- Full pytest suite unchanged: 190 passed, 10 skipped, 1 xpassed

## Task Commits

1. **Task 1: _translate_error() TDD — RED then GREEN** - `e3e1f37` (test)
2. **Task 2: render_docs_section() verified complete** - `db87c7d` (feat)

## Files Created/Modified

- `src/business_generator/dashboard/sidebar.py` - render_docs_section() + _translate_error(); full Streamlit sidebar docs UI
- `tests/test_upload_handler.py` - Wave 0 stub kept + 7 new _translate_error TDD tests added

## Decisions Made

- `_translate_error()` uses case-insensitive substring matching — four patterns sufficient; returns raw string for unrecognised errors, empty string for empty string input
- `render_docs_section()` uses `doc.get("chunks_count", doc.get("total_chunks", "?"))` because `list_ingested_documents()` returns `total_chunks` not `chunks_count` as stated in plan interface docs
- tempfile suffix taken from `os.path.splitext(uf.name)[1]` to preserve file extension so `ingest()` dispatcher routes correctly via `_EXTENSION_DISPATCH`
- Both `_translate_error()` and full `render_docs_section()` implemented in Task 1's GREEN commit — no separate stub phase needed

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] Used actual key name from list_ingested_documents() return dict**
- **Found during:** Task 2 (render_docs_section implementation)
- **Issue:** Plan interface docs show `chunks_count` but `list_ingested_documents()` returns `total_chunks`
- **Fix:** Used `doc.get("chunks_count", doc.get("total_chunks", "?"))` — handles both keys for resilience
- **Files modified:** src/business_generator/dashboard/sidebar.py
- **Verification:** Import check passes; actual dict keys confirmed via REPL
- **Committed in:** e3e1f37 (Task 1 commit)

---

**Total deviations:** 1 auto-fixed (1 bug — wrong dict key name in plan)
**Impact on plan:** Auto-fix necessary for render_docs_section to display correct chunk counts. No scope creep.

## Issues Encountered

None.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- sidebar.py importable — app.py's try/except ImportError will now successfully import render_docs_section
- dashboard/app.py can call render_docs_section() inside `with st.sidebar:` immediately
- 07-03 (analysis panel) and 07-04 (pipeline integration) can proceed in parallel
- Wave 0 test stubs for DASH-03 and DASH-04 remain in place

## Self-Check: PASSED

Key files confirmed:
- src/business_generator/dashboard/sidebar.py exists
- tests/test_upload_handler.py exists and has 7 _translate_error tests

Commits verified:
- e3e1f37 in git log
- db87c7d in git log

---
*Phase: 07-web-dashboard*
*Completed: 2026-03-16*
