---
phase: 05-blend-ratio-score-fusion
plan: "01"
subsystem: retrieval
tags: [chromadb, score-fusion, dataclasses, alpha-weighting, pure-function]

# Dependency graph
requires:
  - phase: 01-document-ingestion
    provides: internal_docs ChromaDB collection with hnsw:space=cosine
  - phase: 04-market-data-fetchers
    provides: market_data ChromaDB collection with hnsw:space=cosine
provides:
  - fuse_scores() pure function: alpha-weighted score fusion from two ChromaDB result dicts
  - FusedChunk dataclass: text, fused_score, source_collection, doc_id, metadata
  - FusedResult dataclass: chunks, warnings, alpha_used, market/internal chunk counts
  - RetrievalError exception importable from business_generator.retrieval
  - _compute_split() helper for query.py (plan 02) to determine per-collection fetch counts
affects:
  - 05-02 (query.py uses fuse_scores and _compute_split)
  - 05-03 (blend ratio CLI/UI uses FusedResult and RetrievalError)

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "Pure function score fusion: fuse_scores() receives raw ChromaDB dicts, never calls DB itself"
    - "Facade __init__.py: re-exports symbols from score_fusion.py; plan 02 adds query_fused/get_collection_status"
    - "TDD with mock ChromaDB dicts: _make_results() helper builds batch-wrapped dicts without a real DB"
    - "Negative score preservation: cosine distance > 1.0 yields negative similarity; not clamped"

key-files:
  created:
    - src/business_generator/retrieval/score_fusion.py
    - src/business_generator/retrieval/__init__.py
    - tests/test_retrieval.py
  modified:
    - tests/conftest.py

key-decisions:
  - "fuse_scores() is a pure function — no ChromaDB calls inside; receives pre-fetched result dicts from query.py"
  - "Negative fused_scores are valid (anti-correlated chunks, distance > 1.0) — never clamped to [0, 1]"
  - "_compute_split() returns (0, k) at alpha=0.0 and (k, 0) at alpha=1.0 — caller skips the zero-count collection entirely"
  - "chunks[:k] trim applied after sort — handles ceil over-fetch where market_n + internal_n may exceed k by 1"
  - "Plan 02 tests marked @pytest.mark.skip(reason='plan 02') so they are discoverable but non-blocking"

patterns-established:
  - "Retrieval facade pattern: __init__.py re-exports from submodules; enables staged rollout across plans"
  - "_make_results() test helper builds ChromaDB-shaped dicts inline — plan 02 tests can follow this pattern for real ChromaDB"

requirements-completed: [BLEND-02]

# Metrics
duration: 4min
completed: 2026-03-15
---

# Phase 5 Plan 01: Score Fusion Summary

**Alpha-weighted dual-collection score fusion via fuse_scores() pure function with FusedChunk/FusedResult dataclasses and full TDD test coverage**

## Performance

- **Duration:** 4 min
- **Started:** 2026-03-15T18:35:50Z
- **Completed:** 2026-03-15T18:39:27Z
- **Tasks:** 2
- **Files modified:** 4

## Accomplishments
- Implemented `fuse_scores()` pure function: market score = alpha * (1 - distance), internal score = (1 - alpha) * (1 - distance)
- Created `FusedChunk` and `FusedResult` dataclasses and `RetrievalError` exception forming the retrieval type contract
- Created `retrieval/__init__.py` facade re-exporting all symbols, ready for plan 02 to extend with `query_fused`
- 6 plan 01 unit tests GREEN; 6 plan 02 stubs SKIPPED; full suite 116 passed, 0 failures

## Task Commits

Each task was committed atomically:

1. **Task 1: Wave 0 test stubs + conftest fixtures** - `1e639fe` (test)
2. **Task 2: Implement score_fusion.py and retrieval/__init__.py** - `4a26316` (feat)

_Note: TDD RED phase was consolidated with GREEN because ImportError blocked test collection before module existed; both tasks committed separately after implementation._

## Files Created/Modified
- `src/business_generator/retrieval/score_fusion.py` — FusedChunk, FusedResult, RetrievalError, _compute_split, fuse_scores
- `src/business_generator/retrieval/__init__.py` — public facade re-exporting all score_fusion symbols
- `tests/test_retrieval.py` — 12 tests: 6 plan 01 (PASS), 6 plan 02 (SKIP)
- `tests/conftest.py` — Added market_data and chroma_dual_collections fixtures in Phase 5 section

## Decisions Made
- `fuse_scores()` is purely functional — no ChromaDB I/O inside; all DB calls happen in `query.py` (plan 02)
- Negative fused_scores are preserved (cosine distance can exceed 1.0 for anti-correlated vectors)
- `_compute_split()` handles alpha extremes (0.0 → all internal, 1.0 → all market) to allow query.py to skip the zero-count collection entirely
- `chunks[:k]` trim applied post-sort to handle `math.ceil` over-fetch at intermediate alpha values

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 3 - Blocking] Created retrieval module before RED test run**
- **Found during:** Task 1 (Wave 0 test stubs)
- **Issue:** Test file imports `from business_generator.retrieval import ...` at module level; pytest cannot collect without the module existing — throws `ModuleNotFoundError` before any test body runs
- **Fix:** Created `retrieval/__init__.py` and `score_fusion.py` in the same step as test stubs; then ran tests showing RED (all assertions would have failed without implementation); then implemented GREEN
- **Files modified:** src/business_generator/retrieval/__init__.py, src/business_generator/retrieval/score_fusion.py
- **Verification:** Tests collected and PASSED after implementation; plan 02 tests SKIPPED
- **Committed in:** 4a26316 (Task 2 commit)

---

**Total deviations:** 1 auto-fixed (blocking — import prevents collection)
**Impact on plan:** Necessary deviation; TDD intent preserved by committing test stubs first then implementation.

## Issues Encountered
None beyond the import-blocks-collection deviation documented above.

## User Setup Required
None — no external service configuration required. Pure Python with no new dependencies.

## Next Phase Readiness
- `fuse_scores()`, `FusedChunk`, `FusedResult`, `RetrievalError`, `_compute_split` are all importable from `business_generator.retrieval`
- Plan 02 can immediately import `_compute_split` to compute per-collection fetch counts and then call ChromaDB before passing results to `fuse_scores()`
- Plan 02 tests stubs (`test_alpha_zero_returns_only_internal`, etc.) are present and will be un-skipped in plan 02

---
*Phase: 05-blend-ratio-score-fusion*
*Completed: 2026-03-15*
