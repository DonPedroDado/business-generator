---
phase: 06-report-generation-citation-grounding
plan: "04"
subsystem: report
tags: [plotly, charts, visualization, yfinance, edgar, reddit, google-trends, pure-function]

# Dependency graph
requires:
  - phase: 06-01
    provides: ChartSpec dataclass and AnalysisResult structure
  - phase: 05-blend-ratio-score-fusion
    provides: FusedChunk with metadata fields by source collection
provides:
  - extract_charts pure function returning ChartSpec list from FusedChunk list
  - Stock price line charts from yfinance OHLCV CSV
  - SEC filing volume bar charts from EDGAR chunks
  - Reddit sentiment bar charts using upvotes as proxy
  - Google Trends line charts with traffic string parsing
affects:
  - "06-05 (generate_report calls extract_charts to populate AnalysisResult.charts_data)"
  - "phase-07 (renders charts via go.Figure(chart_spec.data))"

# Tech tracking
tech-stack:
  added: ["plotly>=5.0"]
  patterns:
    - "Pure function chart extraction — no side effects, no ChromaDB calls, receives pre-fetched chunks"
    - "fig.to_dict() serialization — ChartSpec.data is a plain JSON-serializable dict; go.Figure(data) reconstructs"
    - "Dispatch by metadata['source'] — each private builder filters its own source type"
    - "Silently skip < 2 data points — no warning, no ChartSpec emitted"

key-files:
  created:
    - src/business_generator/report/charts.py
    - tests/test_chart_generation.py (replaced stubs with 11 real tests)
  modified:
    - pyproject.toml (added plotly>=5.0)

key-decisions:
  - "extract_charts implemented all 4 builders in one atomic commit — TDD RED covered all types upfront"
  - "Reddit ordinal labels ('Post 1', 'Post 2') used as x-axis — no date/published_at in Reddit metadata"
  - "_parse_traffic handles 'M+' and 'K+' suffixes; unknown formats return None and are silently excluded"
  - "EDGAR threshold is >= 2 chunks (not >= 2 distinct forms) — mirrors must_haves contract"

patterns-established:
  - "Source dispatch pattern: private _build_{source}_charts filters by metadata['source'] — extensible without if/elif chains in extract_charts"
  - "TDD with all builders implemented before GREEN commit — tests written for full scope, implementation satisfies all at once"

requirements-completed: [REPORT-03]

# Metrics
duration: 3min
completed: 2026-03-15
---

# Phase 6 Plan 4: Chart Extractor Summary

**Plotly chart extractor pure function producing 4 chart types (stock line, EDGAR bar, Reddit sentiment bar, Google Trends line) from FusedChunk metadata, serialized via fig.to_dict()**

## Performance

- **Duration:** ~3 min
- **Started:** 2026-03-15T20:31:44Z
- **Completed:** 2026-03-15T20:34:33Z
- **Tasks:** 2 (TDD: RED + GREEN, both in single atomic implementation pass)
- **Files modified:** 3

## Accomplishments
- Created `extract_charts` pure function dispatching to 4 private chart builders by `metadata["source"]`
- All ChartSpec.data values are `fig.to_dict()` dicts — `go.Figure(chart_spec.data)` reconstructs without error
- Silent skip for < 2 data points across all chart types
- Added `plotly>=5.0` to `pyproject.toml` dependencies
- 11 tests pass with zero skips (replaced all Wave 0 stubs)

## Task Commits

Each task was committed atomically:

1. **Task 1 RED: Failing tests** - `94017b1` (test)
2. **Task 1+2 GREEN: charts.py + pyproject.toml** - `b396d74` (feat)

**Plan metadata:** (docs commit below)

_Note: TDD tasks — RED commit for tests, GREEN commit for full implementation covering both tasks._

## Files Created/Modified
- `src/business_generator/report/charts.py` — extract_charts + 4 private builders (_build_stock_charts, _build_edgar_charts, _build_sentiment_charts, _build_trends_charts)
- `tests/test_chart_generation.py` — 11 real tests replacing Wave 0 stubs; fixtures for all 4 source types
- `pyproject.toml` — added plotly>=5.0 to dependencies list

## Decisions Made

- **All 4 builders in single file:** Plan split into Task 1 (stock+EDGAR) and Task 2 (sentiment+trends) but tests written upfront covered all types. Implemented all 4 builders in one GREEN commit rather than partially implementing Task 1 and iterating.
- **Reddit x-axis:** Reddit metadata has no date field; ordinal labels "Post 1", "Post 2" used as x-axis — documented as code comment per plan.
- **Traffic parse:** `_parse_traffic()` extracts as helper — handles "M+", "K+", plain float, returns None on failure; chunks with None excluded from valid_pairs.
- **EDGAR threshold:** 2 chunks minimum (not 2 distinct form types) per plan's `_build_edgar_charts([]) returns []` and single-chunk skip behavior.

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered

None — plotly was already installed in the environment. All tests green on first implementation pass.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness
- `extract_charts` is ready for `generate_report` (plan 06-05) to call with FusedResult.chunks
- ChartSpec.data serialization verified — Phase 7 can reconstruct with `go.Figure(chart_spec.data)` without re-processing
- Full test suite: 165 passed, 8 skipped (pre-existing from other phases), 0 failures

---
*Phase: 06-report-generation-citation-grounding*
*Completed: 2026-03-15*
