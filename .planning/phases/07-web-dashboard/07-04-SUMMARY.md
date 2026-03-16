---
phase: 07-web-dashboard
plan: "04"
subsystem: ui
tags: [streamlit, fastapi, sse, pipeline, chromadb, fetchers]

# Dependency graph
requires:
  - phase: 07-01
    provides: "SSE infrastructure (sse_client.py, pipeline_runner stub, server.py, StageEvent schema)"
  - phase: 05-blend-ratio-score-fusion
    provides: "query_fused() with alpha-weighted dual-collection retrieval"
  - phase: 06-report-generation-citation-grounding
    provides: "generate_report() -> AnalysisResult with narrative, sources, charts"
  - phase: 04-market-data-fetchers
    provides: "6 fetchers (news/stock/reddit/edgar/rss/trends), ingest_fetch_results()"
provides:
  - "render_main_area() — blend slider, question form, SSE consumer, stage log display"
  - "_compute_blend_preview() — pure function: blend_pct -> (est_market, est_internal)"
  - "run_pipeline() — real async generator yielding 8-stage StageEvent JSON strings"
  - "server.py updated to wrap pipeline_runner events as SSE dicts with 'data' key"
affects: ["07-05", "07-web-dashboard"]

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "Per-stage running/done/failed event pattern for SSE progress tracking"
    - "_extract_keywords() pure function for query string extraction from natural language"
    - "_serialize_result() JSON-safe AnalysisResult serialization with Enum.value handling"

key-files:
  created:
    - src/business_generator/dashboard/main_area.py
  modified:
    - src/business_generator/backend/pipeline_runner.py
    - src/business_generator/backend/server.py
    - tests/test_analysis_ui.py

key-decisions:
  - "run_pipeline yields JSON strings (not StageEvent objects) — avoids circular import with server.py per Phase 07-01 decision"
  - "server.py event_generator wraps pipeline_runner JSON strings as {'data': event_json} dicts — sse_starlette EventSourceResponse accepts dict with 'data' key"
  - "Per-source fault tolerance: each fetch stage yields failed StageEvent and continues; only abort when ALL 6 sources fail"
  - "_extract_keywords() uses simple word-frequency stop-word filter — top 5 keywords extracted for fetch query"
  - "load_llm_config(CONFIG_PATH) + validate_llm_config() called at pipeline start — config errors surface before any network calls"

patterns-established:
  - "Blend preview math: round(k * blend_pct / 100); est_internal = k - est_market — integer rounding, sum always == k"
  - "TDD: tests written first against _compute_blend_preview (RED), then function implemented (GREEN)"

requirements-completed: [DASH-03]

# Metrics
duration: 4min
completed: 2026-03-16
---

# Phase 7 Plan 04: Main Area + Pipeline Runner Summary

**Blend ratio slider with live preview, SSE-driven 8-stage pipeline, and real fetch/blend/report wiring via run_pipeline() async generator**

## Performance

- **Duration:** 4 min
- **Started:** 2026-03-16T00:49:29Z
- **Completed:** 2026-03-16T00:54:03Z
- **Tasks:** 2
- **Files modified:** 4

## Accomplishments

- Implemented `_compute_blend_preview()` as a pure function in `main_area.py` — maps blend_pct (0-100) to (est_market, est_internal) tuple with sum invariant
- Implemented `render_main_area()` with blend slider, question form, SSE consumer calling `stream_analysis()`, and placeholder for report display (plan 07-05)
- Replaced `pipeline_runner.py` stub with real async generator — 6 fetch stages + blend (query_fused) + report (generate_report) + done terminal event
- Updated `server.py` event_generator to yield `{"data": event_json}` dicts instead of bare strings (sse_starlette protocol)
- 9 tests pass (5 blend math + 4 stage log rendering symbols)

## Task Commits

Each task was committed atomically:

1. **Task 1: Blend preview math + stage log tests (TDD GREEN)** - `8e8b787` (feat)
2. **Task 2: render_main_area() + pipeline_runner.run_pipeline() real wiring** - `f7b9ce5` (feat)

**Plan metadata:** (docs commit — see below)

_Note: Task 1 used TDD — tests written first (RED confirmed), then implementation (GREEN)_

## Files Created/Modified

- `src/business_generator/dashboard/main_area.py` - Created: render_main_area() + _compute_blend_preview() pure function
- `src/business_generator/backend/pipeline_runner.py` - Replaced stub with real 8-stage async pipeline generator
- `src/business_generator/backend/server.py` - event_generator now yields {"data": event_json} dicts for sse_starlette
- `tests/test_analysis_ui.py` - Replaced @pytest.mark.skip stub with 9 real tests (blend math + stage log symbols)

## Decisions Made

- `run_pipeline` yields JSON strings (not StageEvent objects) — preserves Phase 07-01 decision: no circular import with server.py
- `server.py` event_generator wraps strings as `{"data": event_json}` dicts — sse_starlette `EventSourceResponse` accepts dicts with "data" key, which maps to the `data:` SSE field
- Per-source fetch fault tolerance: each of 6 fetch stages has its own try/except; yields `failed` StageEvent and continues; only aborts pipeline when ALL 6 sources fail
- `_extract_keywords()` uses simple word-frequency with stop-word exclusion — returns up to 5 keywords as the fetch query string
- LLM config loaded via `load_llm_config(CONFIG_PATH)` + `validate_llm_config()` at pipeline start — errors surface before any network work begins

## Deviations from Plan

None - plan executed exactly as written.

The plan's interface section referred to `load_config()` from `config_loader.py` but the actual API is `load_llm_config(config_path: Path)`. Used the real function directly — this was an interface documentation imprecision, not a functional deviation.

## Issues Encountered

None.

## Next Phase Readiness

- `render_main_area()` is complete with placeholder for report display
- Plan 07-05 fills in `render_report()` and calls it inside `render_main_area()`'s `last_result` block
- Full pipeline end-to-end wired: fetch -> ingest -> blend -> report -> SSE stream

---
*Phase: 07-web-dashboard*
*Completed: 2026-03-16*
