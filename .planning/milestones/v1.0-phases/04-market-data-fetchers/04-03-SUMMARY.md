---
phase: 04-market-data-fetchers
plan: 03
subsystem: api
tags: [yfinance, edgartools, asyncio, sec-edgar, stock-data, tdd]

# Dependency graph
requires:
  - phase: 04-market-data-fetchers
    plan: 01
    provides: BaseFetcher, FetchResult, FetchStatus, FetchStatus.SKIPPED
provides:
  - StockFetcher — per-ticker yf.Ticker().history() wrapped in asyncio.to_thread (SIGNAL-02)
  - EdgarFetcher — edgartools 10-K/10-Q text extraction, EDGAR_IDENTITY required (SIGNAL-04)
affects:
  - 04-06 (market data ingestion pipeline — uses StockFetcher, EdgarFetcher via fetch_all)

# Tech tracking
tech-stack:
  added: []
  patterns:
    - asyncio.to_thread per-ticker pattern — one to_thread call per ticker, then asyncio.gather (thread-safe, mirrors yfinance#2557 recommendation)
    - EDGAR_IDENTITY guard in __init__ — set_identity() called once at construction, not per fetch
    - 10-K/10-Q only scope — 8-K excluded per locked CONTEXT.md decision

key-files:
  created:
    - src/business_generator/fetchers/stock.py
    - src/business_generator/fetchers/edgar.py
  modified:
    - src/business_generator/fetchers/__init__.py (added StockFetcher, EdgarFetcher exports)
    - tests/test_fetchers.py (replaced 2 xfail stubs with 7 passing tests)

key-decisions:
  - "StockFetcher uses per-ticker yf.Ticker objects in separate asyncio.to_thread calls — yf.download([list]) is not thread-safe (yfinance#2557)"
  - "EdgarFetcher set_identity() called at __init__ once — calling per fetch would be redundant and wasteful; identity is session-scoped"
  - "EdgarFetcher imported Company and set_identity at module level — required for patch() in tests to intercept calls correctly"
  - "10-K and 10-Q only scope confirmed in code as _FILING_FORMS constant — 8-K excluded per CONTEXT.md locked decision"

# Metrics
duration: 3min
completed: 2026-03-15
---

# Phase 4 Plan 03: StockFetcher and EdgarFetcher Summary

**StockFetcher (SIGNAL-02) and EdgarFetcher (SIGNAL-04) using per-ticker asyncio.to_thread pattern with partial-failure handling and guard conditions for empty ticker lists and missing credentials**

## Performance

- **Duration:** 3 min
- **Started:** 2026-03-15T14:43:51Z
- **Completed:** 2026-03-15T14:46:51Z
- **Tasks:** 2
- **Files modified:** 4

## Accomplishments

- StockFetcher fetches per-ticker via `yf.Ticker(ticker).history(period="1y")` in separate `asyncio.to_thread` calls — safe against yfinance thread-safety issue (#2557)
- EdgarFetcher extracts 10-K and 10-Q text from SEC EDGAR, scoped to `latest(1)` per form per ticker to balance coverage vs chunking overhead
- Both fetchers handle partial failures: some tickers succeed → PARTIAL; all fail → FAILED; no tickers → SKIPPED
- EdgarFetcher guards against missing EDGAR_IDENTITY env var at both `__init__` and `fetch()` — never raises unhandled errors
- xfail stubs from plan 04-01 promoted to 7 passing tests (4 stock + 3 edgar)
- `fetchers/__init__.py` updated to export both `StockFetcher` and `EdgarFetcher`

## Task Commits

Each task was committed atomically:

1. **Task 1: StockFetcher** - `1fa860b` (feat)
2. **Task 2: EdgarFetcher + package exports** - `78ff3ae` (feat)

_Note: TDD tasks followed RED → GREEN cycle for both tasks_

## Files Created/Modified

- `src/business_generator/fetchers/stock.py` — StockFetcher: per-ticker `yf.Ticker().history()` via `asyncio.to_thread`, SKIPPED/PARTIAL/FAILED logic
- `src/business_generator/fetchers/edgar.py` — EdgarFetcher: `set_identity()` at init, 10-K/10-Q only, `asyncio.to_thread` per ticker
- `src/business_generator/fetchers/__init__.py` — Added `StockFetcher` and `EdgarFetcher` to exports and `__all__`
- `tests/test_fetchers.py` — Replaced 2 xfail stubs with 7 passing tests

## Decisions Made

- StockFetcher creates a new `yf.Ticker` per ticker inside `_fetch_ticker_sync` — calling `yf.Ticker` in the sync thread is safe; `asyncio.to_thread` provides the thread isolation
- EdgarFetcher imports `Company` and `set_identity` at module level (not inside methods) — required so `patch("business_generator.fetchers.edgar.Company", ...)` intercepts the right reference
- `_FILING_FORMS = ["10-K", "10-Q"]` defined as module-level constant with inline comment referencing the CONTEXT.md locked decision — makes auditing easy

## Deviations from Plan

None — plan executed exactly as written.

The mock_edgar_company fixture in conftest.py was already complete from plan 04-01, and `edgar.Company` / `edgar.set_identity` were patchable at module level without adjustment.

## Issues Encountered

None — both TDD RED→GREEN cycles were clean on first attempt.

## Next Phase Readiness

- `StockFetcher` and `EdgarFetcher` are importable from `business_generator.fetchers`
- Both accept `tickers: list[str]` at construction time (populated by `extract_tickers()` from plan 04-01)
- Both are wired for `fetch_all()` use in plan 04-06 — they return `FetchResult` and never raise
- Wave 2 is now 2/4 complete (04-02 news+rss, 04-03 stock+edgar done; 04-04 reddit, 04-05 trends remain)

---
*Phase: 04-market-data-fetchers*
*Completed: 2026-03-15*
