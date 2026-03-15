---
phase: 02-company-identity-pin
plan: "02"
subsystem: database
tags: [sqlite, pydantic, difflib, versioning, identity-store]

# Dependency graph
requires:
  - phase: 02-01
    provides: CompanyIdentity model (Pydantic v2), IdentityResult dataclass, IDENTITY_DB_PATH constant, tmp_identity_db pytest fixture

provides:
  - SQLite singleton store at src/business_generator/identity/store.py
  - get_connection(): WAL-mode SQLite connection with schema migration
  - save_draft(): persist identity as draft row
  - approve_identity(): persist as approved, auto-prune to 3 versions
  - get_active(): return most-recent approved CompanyIdentity or None
  - list_versions(): all rows ordered by version_num DESC
  - revert_to_version(): re-approve prior version as new head row
  - compute_diff(): unified diff string between two CompanyIdentity instances
  - 4 unit tests in tests/test_identity_store.py (all passing)

affects: [02-03, phase-3-sdk, phase-6-prompts]

# Tech tracking
tech-stack:
  added: [sqlite3 (stdlib), difflib (stdlib), datetime.timezone.utc (stdlib)]
  patterns:
    - "SQLite singleton: module-level _conn patched to None by test fixture for isolation"
    - "Versioning: version_num = MAX(version_num)+1 at insert time, never updated"
    - "Pruning: DELETE WHERE id NOT IN (SELECT id ... ORDER BY version_num DESC LIMIT 3)"
    - "Revert-as-insert: revert creates a new approved row rather than mutating history"
    - "Diff via difflib.unified_diff on JSON serialization of model_dump()"

key-files:
  created:
    - src/business_generator/identity/store.py
    - tests/test_identity_store.py
  modified: []

key-decisions:
  - "Revert-as-insert pattern: revert_to_version() inserts a new approved row copying old data_json — history is append-only, nothing is mutated"
  - "get_connection() accepts explicit db_path for test isolation — when db_path is passed, always opens a fresh connection (no singleton caching)"
  - "Pruning threshold is 3 approved rows (not 3 total) — draft rows are never pruned by _prune_old_versions"
  - "compute_diff() uses json.dumps(model_dump()) not model_dump_json() for human-readable indent=2 diff"

patterns-established:
  - "Test isolation pattern: tmp_identity_db fixture monkeypatches _conn to None; all store functions accept db_path kwarg so tests bypass singleton"
  - "Approved-only pruning: only rows with status='approved' are counted and pruned — drafts are kept indefinitely"

requirements-completed: [IDENTITY-02]

# Metrics
duration: 2min
completed: 2026-03-15
---

# Phase 2 Plan 02: Identity Store Summary

**SQLite identity store with singleton connection, approved-version pruning to 3 rows, unified-diff computation, and append-only revert via versioned re-insert**

## Performance

- **Duration:** ~2 min
- **Started:** 2026-03-15T11:31:39Z
- **Completed:** 2026-03-15T11:33:45Z
- **Tasks:** 2 (TDD: RED + GREEN)
- **Files modified:** 2

## Accomplishments

- Implemented full SQLite identity store with WAL mode and auto-migration on first connect
- approve_identity() assigns incrementing version_num and prunes to exactly 3 approved rows
- compute_diff() returns unified diff string via difflib on JSON-serialized model fields
- revert_to_version() re-inserts old data as a new approved row (append-only, no mutation)
- All 4 tests pass; full 39-test suite remains green

## Task Commits

Each task was committed atomically:

1. **Task 1: Wave 0 — test stubs for store** - `23cf893` (test — RED phase)
2. **Task 2: SQLite identity store — CRUD, versioning, pruning, diff, revert** - `e191825` (feat — GREEN phase)

**Plan metadata:** _(docs commit follows)_

_Note: TDD tasks have two commits (test RED → feat GREEN)_

## Files Created/Modified

- `src/business_generator/identity/store.py` — Full SQLite CRUD API: get_connection, save_draft, approve_identity, get_active, list_versions, revert_to_version, compute_diff
- `tests/test_identity_store.py` — 4 unit tests covering approve increment, pruning to 3, diff non-empty, and revert restoration

## Decisions Made

- **Revert-as-insert:** revert_to_version() inserts a new approved row copying old data_json rather than restoring an old row — history is append-only and auditable
- **db_path in get_connection():** When an explicit db_path is provided, a fresh connection is always returned (no singleton caching), ensuring clean test isolation
- **Approved-only pruning:** _prune_old_versions only counts and deletes rows with status='approved'; draft rows are never pruned
- **Diff format:** json.dumps(model_dump(), indent=2) used for difflib input rather than model_dump_json() — produces human-readable multiline output

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered

None.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- store.py exports all 7 functions listed in IDENTITY-02 artifacts spec
- get_active() correctly returns None when no approved identity exists (no exception raised)
- Ready for 02-03: identity pin injection into prompt templates

---
*Phase: 02-company-identity-pin*
*Completed: 2026-03-15*
