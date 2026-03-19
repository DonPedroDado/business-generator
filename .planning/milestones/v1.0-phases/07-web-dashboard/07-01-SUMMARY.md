---
phase: 07-web-dashboard
plan: "01"
subsystem: ui
tags: [fastapi, streamlit, uvicorn, sse-starlette, sqlite, httpx, asyncpraw]

# Dependency graph
requires:
  - phase: 06-report-generation-citation-grounding
    provides: AnalysisResult dataclass used in StageEvent payload schema
  - phase: 05-blend-ratio-score-fusion
    provides: get_collection_status() used by backend
  - phase: 04-market-data-fetchers
    provides: RedditFetcher constructor injection pattern (asyncpraw passed via lifespan)
  - phase: 02-company-identity-pin
    provides: identity/store.py db_path pattern reused in history_db.py
provides:
  - Two-process launcher (__main__.py) spawning uvicorn (8001) + streamlit (8501) subprocesses
  - FastAPI backend with /health and /analyze SSE endpoint (server.py)
  - Async pipeline stub yielding StageEvent JSON strings (pipeline_runner.py)
  - Streamlit app entrypoint with session_state init and sidebar/main_area hooks (app.py)
  - SSE consumer with _render_stage_log stage log rendering (sse_client.py)
  - SQLite history CRUD: init_db, save_analysis, list_analyses, get_analysis, delete_analysis (history_db.py)
  - Wave 0 test stubs for DASH-01 through DASH-04 (5 files, all skipped)
affects:
  - 07-02-upload-panel
  - 07-03-analysis-panel
  - 07-04-pipeline-integration
  - 07-05-history-panel

# Tech tracking
tech-stack:
  added:
    - fastapi (backend server)
    - uvicorn (ASGI server)
    - sse-starlette==3.1.1 (EventSourceResponse)
    - streamlit (dashboard frontend)
    - httpx (SSE client streaming)
    - sqlite3 (stdlib, history store)
  patterns:
    - Two-process subprocess launcher with signal handler teardown
    - asyncpraw injected via FastAPI lifespan into app.state — not imported in dashboard
    - EventSourceResponse wraps async generator of JSON strings (not ServerSentEvent objects)
    - db_path optional parameter for test isolation (mirrors identity/store.py pattern)
    - try/except ImportError for optional sidebar/main_area modules (scaffold-safe imports)

key-files:
  created:
    - src/business_generator/__main__.py
    - src/business_generator/backend/__init__.py
    - src/business_generator/backend/server.py
    - src/business_generator/backend/pipeline_runner.py
    - src/business_generator/dashboard/__init__.py
    - src/business_generator/dashboard/app.py
    - src/business_generator/dashboard/sse_client.py
    - src/business_generator/dashboard/history_db.py
    - tests/test_main_entry.py
    - tests/test_api_server.py
    - tests/test_upload_handler.py
    - tests/test_identity_panel.py
    - tests/test_analysis_ui.py
    - tests/test_history_db.py
  modified: []

key-decisions:
  - "pipeline_runner.py avoids circular import by not importing from server.py at module level — uses inline dict serialization instead of StageEvent.model_dump_json()"
  - "asyncpraw import isolated to backend lifespan only — dashboard/ never imports asyncpraw (event loop conflict avoidance)"
  - "EventSourceResponse wraps async generator yielding raw JSON strings — sse-starlette 3.1.1 handles SSE framing"
  - "history_db uses sqlite3 stdlib (sync) not aiosqlite — history reads happen in Streamlit (sync context)"
  - "HISTORY_DB_PATH = Path(__file__).resolve().parents[3] / 'data' / 'analysis_history.db' — resolves to project root /data/"
  - "dashboard/app.py uses try/except ImportError for sidebar and main_area — survives scaffold phase before those modules exist"

patterns-established:
  - "Backend/dashboard separation: asyncpraw and all async I/O live in backend/ only; dashboard/ is sync Streamlit code"
  - "Stage log rendering: STAGE_ORDER list drives display order; icons ✔/◆/○/✗ map to done/running/missing/failed"
  - "Wave 0 stubs: @pytest.mark.skip(reason=...) decorator on single stub function per test file"

requirements-completed:
  - DASH-01

# Metrics
duration: 4min
completed: 2026-03-16
---

# Phase 7 Plan 01: Web Dashboard Scaffold Summary

**Two-process web app scaffold: FastAPI backend (SSE /analyze), Streamlit dashboard, SQLite history store, and Wave 0 test stubs — foundation for plans 07-02 through 07-05**

## Performance

- **Duration:** 4 min
- **Started:** 2026-03-16T12:56:36Z
- **Completed:** 2026-03-16T13:00:39Z
- **Tasks:** 2 completed
- **Files modified:** 14 files created

## Accomplishments

- history_db.py fully implemented with 7 passing TDD tests (init_db, save_analysis, list_analyses, get_analysis, delete_analysis)
- FastAPI backend with asyncpraw lifespan injection, /health probe, /analyze SSE endpoint backed by async pipeline stub
- Streamlit app entrypoint with session_state initialization and scaffold-safe sidebar/main_area imports
- SSE consumer (sse_client.py) with _render_stage_log rendering 8-stage progress log using ✔/◆/○/✗ icons
- 5 Wave 0 test stubs (DASH-01 to DASH-04) collected by pytest with skip markers — no import errors

## Task Commits

1. **Task 1: Wave 0 test stubs + history_db implementation** - `819350e` (feat)
2. **Task 2: Package inits + launcher + backend + dashboard** - `a41a748` (feat)

## Files Created/Modified

- `src/business_generator/__main__.py` - Two-process launcher with SIGINT/SIGTERM handlers
- `src/business_generator/backend/__init__.py` - Backend package init
- `src/business_generator/backend/server.py` - FastAPI app with StageEvent model, lifespan, /health, /analyze
- `src/business_generator/backend/pipeline_runner.py` - Async generator stub yielding one "done" StageEvent
- `src/business_generator/dashboard/__init__.py` - Dashboard package init
- `src/business_generator/dashboard/app.py` - Streamlit entrypoint with session_state and scaffold imports
- `src/business_generator/dashboard/sse_client.py` - SSE consumer with stream_analysis() and _render_stage_log()
- `src/business_generator/dashboard/history_db.py` - SQLite CRUD for analysis history
- `tests/test_history_db.py` - 7 real TDD tests for history_db
- `tests/test_main_entry.py` - Wave 0 skip stub (DASH-01 launch)
- `tests/test_api_server.py` - Wave 0 skip stub (DASH-01 SSE)
- `tests/test_upload_handler.py` - Wave 0 skip stub (DASH-02)
- `tests/test_identity_panel.py` - Wave 0 skip stub (DASH-04)
- `tests/test_analysis_ui.py` - Wave 0 skip stub (DASH-03)

## Decisions Made

- pipeline_runner.py serializes StageEvent manually to avoid circular import with server.py (server defines StageEvent, runner imported by server)
- asyncpraw import restricted to backend lifespan — Streamlit has conflicting event loop management (pre-existing decision from Phase 04-04)
- EventSourceResponse wraps async generator of raw JSON strings; sse-starlette 3.1.1 handles SSE framing overhead
- history_db uses sqlite3 (stdlib sync) rather than aiosqlite — Streamlit runs in sync context
- dashboard/app.py uses try/except ImportError for sidebar/main_area to survive scaffold phase

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered

None.

## User Setup Required

None - no external service configuration required for this scaffold plan.

## Next Phase Readiness

- All scaffold files exist and are importable — 07-02 through 07-05 can proceed
- backend/server.py and dashboard/app.py ready for panel modules to be added
- history_db fully functional — DASH-05 history panel (07-05) can use it immediately
- Wave 0 test stubs in place — each plan will fill in real tests as panels are built

## Self-Check: PASSED

All 4 key files found on disk. Both task commits (819350e, a41a748) verified in git history.

---
*Phase: 07-web-dashboard*
*Completed: 2026-03-16*
