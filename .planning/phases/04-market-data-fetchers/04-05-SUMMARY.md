---
phase: 04-market-data-fetchers
plan: 05
subsystem: api
tags: [trendspyg, asyncio, google-trends, fetchers, degradation]

# Dependency graph
requires:
  - phase: 04-market-data-fetchers
    plan: 01
    provides: BaseFetcher, FetchResult, FetchStatus, xfail stub for test_trends_fetcher_degradation
provides:
  - TrendsFetcher — trendspyg.download_google_trends_rss wrapped in asyncio.to_thread + asyncio.wait_for(20s)
  - _fetch_trends_sync — sync adapter converting RSS trend dicts to (text, metadata) tuples
  - 5 trends tests (SUCCESS path + 4 degradation variants), all passing (no xfail)
affects:
  - 04-06 (market data ingestion — TrendsFetcher available in fetcher list)

# Tech tracking
tech-stack:
  added: []
  patterns:
    - asyncio.to_thread(_fetch_trends_sync, query) + asyncio.wait_for(timeout=20.0) for sync HTTP library isolation
    - blanket except Exception catch after TimeoutError — trendspyg has undocumented failure modes
    - trendspyg RSS (not CSV) chosen — fast (0.2s), no browser automation required, available without Chrome

key-files:
  created:
    - src/business_generator/fetchers/trends.py
  modified:
    - src/business_generator/fetchers/__init__.py (added TrendsFetcher export)
    - tests/test_fetchers.py (xfail stub promoted to 5 passing tests)

key-decisions:
  - "TrendsFetcher uses download_google_trends_rss (not download_google_trends_csv) — RSS path is 0.2s vs 10s+browser automation; 20s timeout is aggressive enough for RSS, not CSV"
  - "trendspyg.download_google_trends_rss called with include_images=False, include_articles=False — reduces payload; query context added via metadata field since RSS returns global trending topics not query-filtered results"
  - "source_url in metadata set to explore_link (non-empty string) — complies with ChromaDB no-None-metadata rule and provides useful drill-down link"
  - "test_trends_timeout patches asyncio.wait_for directly (not asyncio.to_thread) — ensures TimeoutError is caught at the wait_for boundary, not inside _fetch_trends_sync"

patterns-established:
  - "Pattern: trendspyg.download_google_trends_rss is the correct entry point — not a class, not a method on an instance; RESEARCH.md code example was accurate in structure if not exact API"
  - "Pattern: All metadata values are non-empty strings (trend, traffic, explore_link) or query str — no None values for ChromaDB compatibility"

requirements-completed: [SIGNAL-06]

# Metrics
duration: 5min
completed: 2026-03-15
---

# Phase 4 Plan 05: TrendsFetcher Summary

**TrendsFetcher wrapping trendspyg RSS (0.2s path) in asyncio.to_thread + asyncio.wait_for(20s) with blanket exception catch — timeout, HTTP 429, JSONDecodeError, and generic exceptions all return FetchResult(FAILED) without raising**

## Performance

- **Duration:** 5 min
- **Started:** 2026-03-15T14:52:45Z
- **Completed:** 2026-03-15T14:57:30Z
- **Tasks:** 1
- **Files modified:** 3

## Accomplishments

- trendspyg API surface read from source before writing any code — confirmed `download_google_trends_rss(output_format='dict')` returns `List[Dict]` with `trend`, `traffic`, `published`, `explore_link` fields; no class instantiation needed; has built-in 5-min TTL cache
- TrendsFetcher.fetch() never raises — asyncio.TimeoutError caught first, then blanket `except Exception` catches DownloadError, RateLimitError, InvalidParameterError, and any undocumented trendspyg failures
- xfail stub from plan 04-01 promoted to 5 fully passing tests with distinct assertion profiles per failure mode

## trendspyg API Surface (Verified at Implementation)

Verified from `trendspyg` v0.4.0 source:

- **Entry point:** `trendspyg.download_google_trends_rss(geo='US', output_format='dict', include_images=True, include_articles=True, max_articles_per_trend=5, cache=True) -> List[Dict]`
- **Return type:** `List[Dict]` where each dict has: `trend` (str), `traffic` (str), `published` (datetime|str|None), `explore_link` (str), optionally `image` (dict) and `news_articles` (List[Dict])
- **Exceptions:** `DownloadError`, `RateLimitError`, `InvalidParameterError` (all subclass `TrendspygException` < `Exception`); plus standard `requests.exceptions` propagated upstream
- **Caching:** Built-in 5-min TTL RSS cache (separate from FetchCache in plan 04-01)
- **Decision:** Use RSS path (0.2s) not CSV path (10s + Selenium browser automation) — 20s timeout is calibrated for RSS

## Task Commits

Each task was committed atomically:

1. **Task 1: TrendsFetcher (trendspyg, 20s timeout, all-exception degradation)** - `83dc0eb` (feat)

**Plan metadata:** (committed after SUMMARY)

_Note: TDD task followed RED → GREEN cycle_

## Files Created/Modified

- `src/business_generator/fetchers/trends.py` — TrendsFetcher + _fetch_trends_sync; RSS trend dicts converted to plain-text strings with explore_link as source_url
- `src/business_generator/fetchers/__init__.py` — Added TrendsFetcher to exports and __all__
- `tests/test_fetchers.py` — xfail stub replaced with 5 passing async tests: degradation (SUCCESS), timeout, http_error, json_error, generic_exception

## Decisions Made

- Used `download_google_trends_rss` (RSS fast path, 0.2s) rather than `download_google_trends_csv` (requires Selenium browser — unreliable in server contexts and 10s+ execution)
- `include_images=False, include_articles=False` to minimize payload — trend name and traffic volume are sufficient signal for downstream LLM queries
- `source_url` set to `explore_link` (not empty string) so each metadata entry has a useful drill-down URL; complies with ChromaDB no-None requirement
- test_trends_timeout patches `asyncio.wait_for` directly (not `asyncio.to_thread`) — this is the correct boundary to test since TrendsFetcher's except catches TimeoutError at the wait_for level

## Deviations from Plan

None - plan executed exactly as written. trendspyg API surface matched RESEARCH.md intent (function-based call, list return) though exact function name and parameters required source verification as planned.

## Issues Encountered

None — trendspyg installed and importable. API surface verified from source matched the plan's structural assumption closely. TDD RED→GREEN cycle completed in single pass.

## User Setup Required

None - no external service configuration required. trendspyg uses Google's public Trends RSS feed without authentication.

## Next Phase Readiness

- TrendsFetcher available from `business_generator.fetchers` package alongside all 5 other fetchers
- All 6 SIGNAL requirements now have complete implementations (SIGNAL-01 through SIGNAL-06)
- Plan 04-06 can wire TrendsFetcher into fetch_all() with all 6 fetchers for the complete market data ingestion pipeline

---
*Phase: 04-market-data-fetchers*
*Completed: 2026-03-15*
