---
phase: 09-dashboard-identity-generation
plan: "01"
subsystem: testing
tags: [tdd, pytest, streamlit, identity, sidebar, mocking]

# Dependency graph
requires:
  - phase: 07-web-dashboard
    provides: sidebar.py with render_identity_section() and mock patterns established
  - phase: 02-company-identity-pin
    provides: IdentityResult, IdentityStatus, generate_identity, approve_identity interfaces
provides:
  - 7 RED failing tests defining the contract for identity generation flow in sidebar
  - Test coverage for IDENTITY-01, IDENTITY-02, and DASH-04 requirements
  - RED baseline that Plan 02 must turn GREEN
affects:
  - 09-02: plan 02 must implement sidebar.py changes to turn these 7 RED tests GREEN

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "TDD RED phase: write failing tests before implementation"
    - "MagicMock st.status context manager: __enter__ returns MagicMock for `with st.status(...)` pattern"
    - "Patch string path for not-yet-existing sidebar attributes: 'business_generator.dashboard.sidebar.generate_identity'"

key-files:
  created: []
  modified:
    - tests/test_identity_panel.py

key-decisions:
  - "Tests patch generate_identity and compute_diff via string path only — they do not exist in sidebar.py yet"
  - "Tests use natural assertion failures (not xfail markers) for a clean RED→GREEN story in Plan 02"
  - "status context manager mocked with __enter__=MagicMock(return_value=MagicMock()) to handle `with st.status(...) as status:` pattern"

patterns-established:
  - "st.status mock pattern: mock_st.status.return_value.__enter__ = MagicMock(return_value=status_ctx)"

requirements-completed: [IDENTITY-01, IDENTITY-02, DASH-04]

# Metrics
duration: 2min
completed: 2026-03-17
---

# Phase 9 Plan 01: Identity Generation Flow — RED Test Stubs Summary

**7 failing unit tests defining the contract for generate_identity() integration into render_identity_section(), covering button enable/disable, status-based error handling, edit mode entry, approve flow, and diff display**

## Performance

- **Duration:** 2 min
- **Started:** 2026-03-17T18:36:04Z
- **Completed:** 2026-03-17T18:37:30Z
- **Tasks:** 2 (TDD: RED write + confirm baseline)
- **Files modified:** 1

## Accomplishments
- Added imports for IdentityStatus and IdentityResult at top of test file
- Wrote 7 new failing test functions (Tests 8-14) appended after existing Test 7
- Confirmed RED baseline: 7 original tests PASS, 7 new tests FAIL against unmodified sidebar.py
- All 14 tests collect cleanly with no import errors or syntax errors

## Task Commits

Each task was committed atomically:

1. **Task 1+2: Write and confirm 7 RED test stubs** - `9c4bfc3` (test)

**Plan metadata:** (docs commit — see below)

## Files Created/Modified
- `tests/test_identity_panel.py` - Added 7 failing test functions for identity generation flow (Tests 8-14) and IdentityStatus/IdentityResult imports

## Decisions Made
- Tests use natural assertion failures rather than `xfail` markers — cleaner RED→GREEN story for Plan 02 executor
- `generate_identity` and `compute_diff` patched by string path only (they don't exist in sidebar.py yet — Plan 02 adds them)
- `st.status` context manager mocked with `__enter__ = MagicMock(return_value=status_ctx)` pattern to prevent AttributeError when sidebar uses `with st.status(...) as status:`

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered
None

## User Setup Required
None - no external service configuration required.

## Next Phase Readiness
- RED baseline confirmed: Plan 02 has a precise pass/fail signal for implementation
- Plan 02 must: add `generate_identity` and `compute_diff` imports to sidebar.py, add generate button (with disabled logic based on `list_ingested_documents`), add `with st.status(...)` block for generation, populate session_state on success (entering edit mode), handle LLM_ERROR via status.update, show diff expander for re-gen scenario, and support `_ie_is_first_pin` flow for first-time confirm

---
*Phase: 09-dashboard-identity-generation*
*Completed: 2026-03-17*
