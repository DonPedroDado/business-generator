---
phase: 11-dashboard-ux-gap-closure
plan: 01
subsystem: ui
tags: [streamlit, dashboard, identity-guard, url-crawl, tdd]

# Dependency graph
requires:
  - phase: 01-document-ingestion
    provides: ingest(url=...) routing via ingestion.manager
  - phase: 02-company-identity-pin
    provides: get_active() from identity.store
  - phase: 07-web-dashboard
    provides: sidebar.py and main_area.py dashboard files

provides:
  - URL crawl block in sidebar render_docs_section() — users can index web content without leaving the dashboard
  - Identity guard on Run Analysis button — disabled with tooltip when no identity pinned

affects: [phase-07-web-dashboard, phase-08-python-sdk, phase-09-dashboard-identity-generation]

# Tech tracking
tech-stack:
  added: []
  patterns:
    - TDD RED-GREEN: stub all tests first (all fail), then implement to pass
    - sys.modules patching for deferred imports inside function bodies (main_area pattern)
    - patch.object on loaded module object to override module-level names after import

key-files:
  created:
    - tests/test_url_crawl_ui.py
    - tests/test_run_analysis_guard.py
  modified:
    - src/business_generator/dashboard/sidebar.py
    - src/business_generator/dashboard/main_area.py

key-decisions:
  - "get_active imported at main_area module top (not inside render_main_area) — matches sidebar.py pattern; allows patch.object to intercept"
  - "URL crawl block inserted between file uploader finally block and Indexed Documents subheader — minimal insertion point, no structural change"
  - "help=None when analysis is running (even if identity exists) — no redundant tooltip when button disabled for a different reason"
  - "sys.modules patching used for deferred imports in render_main_area — st/sse_client/history_db all imported inside function body; patch.object used for module-level get_active"
  - "st.rerun() called after with st.status() block closes, on SUCCESS only — prevents rerun inside context manager"

patterns-established:
  - "Deferred-import test pattern: patch sys.modules entries for modules imported inside function body; patch.object for module-level names"
  - "URL crawl block: col1 text_input + col2 button in 4:1 columns; disabled guard on empty/crawling; scheme validation before crawl attempt"

requirements-completed: [INGEST-04, DASH-01]

# Metrics
duration: 18min
completed: 2026-03-19
---

# Phase 11 Plan 01: Dashboard UX Gap Closure Summary

**URL crawl widget added to sidebar and Run Analysis button guarded with identity check — INGEST-04 and DASH-01 resolved, 9 new tests green**

## Performance

- **Duration:** ~18 min
- **Started:** 2026-03-19T14:30:00Z
- **Completed:** 2026-03-19T14:48:00Z
- **Tasks:** 3 (TDD RED, GREEN sidebar, GREEN main_area)
- **Files modified:** 4

## Accomplishments
- Added URL crawl block to `render_docs_section()` — users enter a URL, click Crawl, see chunk count on success or translated error on failure; invalid schemes caught inline before any network call
- Guarded Run Analysis button: disabled with tooltip "Pin a company identity first" when no identity pinned; disabled without tooltip when analysis already running
- 9 new unit tests covering all behaviors; full test suite passes (234 passed, 1 pre-existing failure unrelated to this work)

## Task Commits

Each task was committed atomically:

1. **Task 1: TDD RED stubs** - `59c48f5` (test)
2. **Task 2: URL crawl block in sidebar.py** - `0c0a293` (feat)
3. **Task 3: Identity guard in main_area.py** - `4488acb` (feat)

**Plan metadata:** (docs commit — created after this summary)

_Note: TDD tasks have test → feat commit pairs per task._

## Files Created/Modified
- `tests/test_url_crawl_ui.py` - 6 unit tests for URL crawl widget behaviors (text input, disabled state, scheme warning, success/failure status, field clear)
- `tests/test_run_analysis_guard.py` - 3 unit tests for Run Analysis identity guard (disabled when no identity, tooltip presence/absence, disabled when running)
- `src/business_generator/dashboard/sidebar.py` - URL crawl block inserted in `render_docs_section()` between file uploader and Indexed Documents subheader
- `src/business_generator/dashboard/main_area.py` - `get_active` import at module top; Run Analysis button extended with `no_identity` guard and `submit_help` tooltip

## Decisions Made
- `get_active` added at module top of `main_area.py` (not inside `render_main_area`) to enable `patch.object` interception in tests — matches existing pattern in `sidebar.py`
- Test patching strategy for deferred imports: use `patch.dict(sys.modules, ...)` for modules imported inside the function body (`streamlit`, `sse_client`, `history_db`); use `patch.object(main_area, "get_active", ...)` for the module-level name
- `help=None` when `analysis_running=True` but identity exists — tooltip only appears for the "no identity" state, not whenever the button is disabled

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] Fixed test patching strategy for deferred imports**
- **Found during:** Task 3 (identity guard implementation)
- **Issue:** Plan suggested patching `business_generator.dashboard.main_area.stream_analysis` but that name doesn't exist at module level — `stream_analysis` is a deferred import inside `render_main_area()` body. `patch()` raised `AttributeError`.
- **Fix:** Used `patch.dict(sys.modules, {...})` to inject mock module objects for `sse_client` and `history_db` so deferred `from ... import` calls resolve to mocks; used `patch.object(main_area, "get_active", ...)` for the module-level name added in implementation.
- **Files modified:** `tests/test_run_analysis_guard.py`
- **Verification:** All 3 identity guard tests pass
- **Committed in:** `4488acb` (Task 3 commit)

---

**Total deviations:** 1 auto-fixed (Rule 1 - bug in test infrastructure)
**Impact on plan:** Auto-fix necessary for test correctness. No scope creep. Production code unchanged from plan spec.

## Issues Encountered
- Deferred import pattern in `render_main_area()` required a different mock strategy than the plan's suggested `patch("...main_area.stream_analysis")` — resolved by using `sys.modules` patching for the deferred module-level names.

## User Setup Required
None - no external service configuration required.

## Next Phase Readiness
- Phase 11 is complete: INGEST-04 and DASH-01 are satisfied
- Dashboard is now fully functional for first-time users (cannot accidentally start analysis before pinning identity)
- All v1 functionality (file upload, URL crawl, identity generation, analysis) accessible via the dashboard

---
*Phase: 11-dashboard-ux-gap-closure*
*Completed: 2026-03-19*
