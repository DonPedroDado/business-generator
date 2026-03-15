---
phase: 04-market-data-fetchers
plan: 02
subsystem: api
tags: [newsapi-python, feedparser, httpx, asyncio, asyncio.to_thread, rss, news-api]

# Dependency graph
requires:
  - phase: 04-market-data-fetchers
    plan: 01
    provides: BaseFetcher, FetchResult, FetchStatus data contracts; xfail stubs for SIGNAL-01/05

provides:
  - NewsFetcher wrapping newsapi-python /everything endpoint via asyncio.to_thread
  - RSSFetcher fetching multiple RSS/Atom feed URLs via httpx.AsyncClient + feedparser
  - SKIPPED status for missing configuration (no NEWS_API_KEY, empty feed_urls)
  - PARTIAL status for mixed success/failure across multiple RSS URLs
  - No-None metadata guarantee — all metadata fields default to empty string

affects:
  - 04-06 (market data ingestion pipeline can wire NewsFetcher + RSSFetcher into fetch_all)

# Tech tracking
tech-stack:
  added: []  # newsapi-python, httpx, feedparser already added to pyproject.toml in 04-01
  patterns:
    - asyncio.to_thread for wrapping synchronous library calls (newsapi-python, feedparser) in async fetchers
    - httpx.AsyncClient as context manager per-call (mirrors aiosqlite per-call connect pattern from 04-01)
    - FetchStatus.PARTIAL for multi-URL fetchers where subset of sources fail

key-files:
  created:
    - src/business_generator/fetchers/news.py
    - src/business_generator/fetchers/rss.py
  modified:
    - src/business_generator/fetchers/__init__.py (added NewsFetcher, RSSFetcher exports)
    - tests/test_fetchers.py (replaced xfail stubs with 6 passing tests)

key-decisions:
  - "NewsFetcher._fetch_sync called via asyncio.to_thread — NewsApiClient is sync-only; no async wrapper in newsapi-python"
  - "RSSFetcher._fetch_one creates a new httpx.AsyncClient per URL call — mirrors per-call aiosqlite pattern; connection reuse optimization deferred"
  - "feedparser.parse wrapped in asyncio.to_thread inside _fetch_one — feedparser is CPU-bound sync; keeps RSSFetcher fully non-blocking"
  - "Articles with both None title and None description are skipped — text.strip() of '\\n\\n' is empty string, if not text continue"
  - "RSSFetcher.fetch() query param accepted but not used — RSS returns fixed content; query for interface consistency only"

patterns-established:
  - "Pattern: all fetcher metadata fields default to empty string ('') not None — ChromaDB metadata cannot store None values"
  - "Pattern: fetcher SKIPPED when required config absent — enables fetch_all() to run mixed fetcher suites without crashing on unconfigured sources"
  - "Pattern: multi-URL fetcher returns PARTIAL when subset fails — not all-or-nothing; partial results surfaced to caller"

requirements-completed: [SIGNAL-01, SIGNAL-05]

# Metrics
duration: 2min
completed: 2026-03-15
---

# Phase 4 Plan 02: NewsFetcher + RSSFetcher Summary

**NewsFetcher wrapping newsapi-python via asyncio.to_thread and RSSFetcher with httpx async fetch + feedparser; both degrade gracefully to SKIPPED/PARTIAL/FAILED without unhandled exceptions**

## Performance

- **Duration:** 2 min
- **Started:** 2026-03-15T14:39:37Z
- **Completed:** 2026-03-15T14:41:49Z
- **Tasks:** 2
- **Files modified:** 4

## Accomplishments

- NewsFetcher wraps NewsApiClient.get_everything in asyncio.to_thread — returns SUCCESS with formatted documents, SKIPPED on missing key, FAILED on API exceptions; no unhandled raises
- RSSFetcher fetches multiple RSS/Atom URLs via httpx.AsyncClient with per-URL error isolation — SUCCESS, PARTIAL, FAILED, and SKIPPED statuses all implemented
- All metadata fields guaranteed non-None (url, publishedAt, published default to "") — ChromaDB metadata constraint satisfied
- 6 xfail stubs promoted to 6 fully passing tests; 04-03..05 xfail stubs unaffected
- NewsFetcher and RSSFetcher exported from `business_generator.fetchers` package root

## Task Commits

Each task was committed atomically:

1. **Task 1: NewsFetcher (newsapi-python, asyncio.to_thread)** - `700af4e` (feat)
2. **Task 2: RSSFetcher (httpx async + feedparser)** - `3931874` (feat)

**Plan metadata:** (committed after SUMMARY)

_Note: Both TDD tasks followed RED → GREEN cycle; no REFACTOR pass needed_

## Files Created/Modified

- `src/business_generator/fetchers/news.py` - NewsFetcher: asyncio.to_thread wrapper over NewsApiClient.get_everything with SKIPPED/FAILED/SUCCESS statuses
- `src/business_generator/fetchers/rss.py` - RSSFetcher: httpx.AsyncClient multi-URL fetch with feedparser.parse in asyncio.to_thread; per-URL error isolation for PARTIAL status
- `src/business_generator/fetchers/__init__.py` - Added NewsFetcher and RSSFetcher to package exports
- `tests/test_fetchers.py` - Replaced 2 xfail stubs with 6 passing tests (3 news, 3 rss)

## Decisions Made

- `asyncio.to_thread` wraps both `_fetch_sync` (NewsFetcher) and `feedparser.parse` (RSSFetcher) — both libraries are sync-only and CPU-bound; to_thread prevents event loop blocking
- `httpx.AsyncClient` created fresh per `_fetch_one` call in RSSFetcher — consistent with aiosqlite per-call pattern from 04-01; avoids connection state sharing between URLs
- `query` parameter accepted by RSSFetcher.fetch() but not used for filtering — RSS feeds return fixed content; parameter included for BaseFetcher interface consistency
- Articles with both None title and description are silently skipped — `f"{title}\\n\\n{description}".strip()` produces empty string, `if not text: continue` drops them

## Deviations from Plan

None - plan executed exactly as written. Both implementations matched the plan's code templates. TDD cycle passed on first GREEN attempt for both tasks.

## Issues Encountered

None — all tests passed on first GREEN run for both tasks.

## User Setup Required

None - no external service configuration required at implementation time. NEWS_API_KEY env var is required at runtime but not during development (absent key correctly returns SKIPPED).

## Next Phase Readiness

- `NewsFetcher` and `RSSFetcher` importable from `business_generator.fetchers` — ready for use in fetch_all() pipeline
- Both fetchers conform to BaseFetcher interface — pass into `fetch_all([NewsFetcher(...), RSSFetcher(...)])` without modification
- SIGNAL-01 and SIGNAL-05 requirements fulfilled — SIGNAL-02/03/04/06 addressed in plans 04-03..05
- xfail stubs for 04-03..05 (stock, edgar, reddit, trends fetchers) remain in place and unaffected

## Self-Check: PASSED

- FOUND: src/business_generator/fetchers/news.py
- FOUND: src/business_generator/fetchers/rss.py
- FOUND: .planning/phases/04-market-data-fetchers/04-02-SUMMARY.md
- FOUND commit: 700af4e (Task 1 — NewsFetcher)
- FOUND commit: 3931874 (Task 2 — RSSFetcher)

---
*Phase: 04-market-data-fetchers*
*Completed: 2026-03-15*
