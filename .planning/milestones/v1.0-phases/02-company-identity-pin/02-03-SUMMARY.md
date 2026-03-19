---
phase: 02-company-identity-pin
plan: 03
subsystem: identity
tags: [sqlite, litellm, chromadb, pydantic, logging, primacy-injection]

# Dependency graph
requires:
  - phase: 02-01
    provides: generate_identity() with LiteLLM + ChromaDB integration
  - phase: 02-02
    provides: SQLite store with approve_identity, get_active, versioning

provides:
  - render_prose() formats CompanyIdentity as natural-language paragraph with [COMPANY IDENTITY] header
  - inject_identity() prepends approved identity system message at primacy position (index 0)
  - manager.py stable public API (generate_identity, approve_identity, get_active_identity, compute_diff, list_versions, revert_to_version)
  - RuntimeError with descriptive message when inject_identity called with no approved identity
  - Debug logging emitting company_name and industry on every inject_identity call
affects: [phase-03-sdk-contracts, phase-06-prompt-templates, all LLM-calling phases]

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "Primacy injection: identity always prepended as first system message in messages list"
    - "Manager facade: downstream phases import only from manager.py, not generator/store directly"
    - "TDD RED/GREEN: test stubs committed first, implementation committed in separate GREEN commit"
    - "RuntimeError pattern: raise with actionable message telling user exactly what to run"

key-files:
  created:
    - src/business_generator/identity/injector.py
    - src/business_generator/identity/manager.py
    - tests/test_identity_injector.py
  modified: []

key-decisions:
  - "inject_identity() calls store.get_active() when no identity kwarg — raises RuntimeError if None; never silently swallows missing identity"
  - "manager.py is a thin facade — no business logic, only delegation to generator and store — keeps them independently testable"
  - "render_prose() appends additional_context only when not None — avoids empty 'Additional context: None' in output"
  - "inject_identity() always returns a new list ([identity_msg] + messages) — never mutates the caller's messages list"

patterns-established:
  - "Primacy position: identity system message always at index 0, before any other messages"
  - "Manager facade pattern: all downstream phases use manager.py as the single import surface"

requirements-completed: [IDENTITY-03]

# Metrics
duration: 3min
completed: 2026-03-15
---

# Phase 2 Plan 3: Injector and Manager API Summary

**Primacy-position prompt injection via inject_identity() + stable manager.py public API wiring generator and store for Phases 3+**

## Performance

- **Duration:** 3 min
- **Started:** 2026-03-15T11:51:57Z
- **Completed:** 2026-03-15T11:54:43Z
- **Tasks:** 2
- **Files modified:** 3

## Accomplishments

- inject_identity() prepends approved company identity as first (primacy) system message in every LLM prompt
- render_prose() formats CompanyIdentity as a clean natural-language paragraph starting with [COMPANY IDENTITY — DO NOT MODIFY]
- manager.py exposes the stable 6-function public API that all downstream phases will use
- All 3 injector tests pass; full 42-test suite green

## Task Commits

Each task was committed atomically:

1. **Task 1: TDD RED — injector test stubs** - `b86c758` (test)
2. **Task 2: Injector + manager — GREEN implementation** - `1256fb3` (feat)

**Plan metadata:** (docs commit — see below)

_Note: TDD tasks have two commits (RED stubs then GREEN implementation)_

## Files Created/Modified

- `src/business_generator/identity/injector.py` - render_prose() + inject_identity() for primacy-position injection
- `src/business_generator/identity/manager.py` - public facade API for Phases 3+ (6 functions delegating to generator/store)
- `tests/test_identity_injector.py` - 3 unit tests: prepend behavior, RuntimeError on missing identity, prose format

## Decisions Made

- inject_identity() raises RuntimeError (not returns None) when no approved identity — callers should never silently proceed without identity context
- manager.py is a thin facade with no business logic — keeps generator and store independently testable while giving downstream phases a stable import surface
- render_prose() appends additional_context only when not None — avoids "Additional context: None" in output
- inject_identity() returns a new list rather than mutating the caller's messages — safer for callers that reuse the messages list

## Deviations from Plan

None — plan executed exactly as written. (store.py from 02-02 was already in place when execution began.)

## Issues Encountered

None.

## User Setup Required

None — no external service configuration required.

## Next Phase Readiness

- IDENTITY-03 satisfied: every LLM prompt can now receive the approved company identity at primacy position
- manager.py is the stable import surface for Phase 3 (SDK contracts) and Phase 6 (prompt templates)
- inject_identity() ready to be called from any LLM routing code in downstream phases

---
*Phase: 02-company-identity-pin*
*Completed: 2026-03-15*
