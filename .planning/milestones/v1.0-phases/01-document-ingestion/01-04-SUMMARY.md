---
phase: 01-document-ingestion
plan: "04"
subsystem: ingestion
tags: [crawl4ai, web-crawl, bfs, async, playwright, chunking]

requires:
  - phase: 01-01
    provides: IngestResult, IngestStatus, store_chunks, build_metadata, compute_doc_id, replace_if_exists, is_valid_chunk, token_count
provides:
  - Async ingest_url_async() entry point that BFS-crawls a URL up to depth 2 (same domain, max 50 pages)
  - Synchronous ingest_url() wrapper for non-async callers
  - Sparse/JS-rendered page detection with "JavaScript rendering" warning
  - source_url metadata field populated per chunk for retrieval attribution
  - URL-stable doc_id (SHA-256 of start_url bytes) enabling deduplication on re-crawl
affects:
  - 01-05 (pipeline integration)
  - Phase 5 (retrieval blend — source_url enables attribution)

tech-stack:
  added: [crawl4ai, pytest-asyncio]
  patterns:
    - BFSDeepCrawlStrategy with max_depth=2, include_external=False, max_pages=50
    - Paragraph-boundary markdown chunking with overlap accumulator
    - URL-based doc_id (not content hash) for stable re-crawl replacement

key-files:
  created:
    - src/business_generator/ingestion/parsers/web.py
    - tests/test_web.py
  modified: []

key-decisions:
  - "doc_id = SHA-256 of start_url bytes (not page content) — re-crawling same URL always replaces prior crawl"
  - "Sparse page threshold: < CRAWL_MIN_WORDS_PER_PAGE (50) words triggers JS-rendering warning and skip"
  - "Playwright bootstrap errors surfaced with actionable message: 'playwright install chromium'"
  - "BFS domain restriction enforced by crawl4ai include_external=False — not re-checked in ingest logic"

patterns-established:
  - "Web parser pattern: _crawl() coroutine isolated for easy mocking in tests"
  - "AsyncMock patch on _crawl for unit tests avoids any network dependency"

requirements-completed: [INGEST-04]

duration: 8min
completed: 2026-03-14
---

# Phase 1 Plan 4: Web Crawl Ingestion Summary

**Async BFS web crawler using crawl4ai with depth-2 same-domain cap, sparse-page JS detection, and source_url metadata per chunk**

## Performance

- **Duration:** 8 min
- **Started:** 2026-03-14T20:55:53Z
- **Completed:** 2026-03-14T20:56:01Z
- **Tasks:** 1
- **Files modified:** 2

## Accomplishments
- `ingest_url_async()` async entry point wraps crawl4ai BFSDeepCrawlStrategy with max_depth=2, include_external=False, max_pages=50
- Sparse/JS-rendered page detection: pages with fewer than 50 words emit a "JavaScript rendering" warning and are not stored
- `source_url` metadata field populated from each crawled page's URL for retrieval attribution
- URL-stable `doc_id` (SHA-256 of start_url) ensures re-crawl replaces old content
- Synchronous `ingest_url()` wrapper for non-async callers via `asyncio.run()`
- Both test_web.py tests pass: BFS domain control and sparse-page warning behavior

## Task Commits

Implementation was present in the 01-01 bootstrap commit (scaffold included stubs that were already filled):

1. **Task 1: Web crawl ingestion with BFS depth/domain control** - `d12844f` (feat, bundled in 01-01)

**Plan metadata:** (see final docs commit)

## Files Created/Modified
- `src/business_generator/ingestion/parsers/web.py` - Async BFS crawler using crawl4ai, paragraph chunker, sparse-page detection
- `tests/test_web.py` - Unit tests using AsyncMock to mock _crawl; test BFS domain filtering and sparse-page warning

## Decisions Made
- `doc_id` is SHA-256 of the start URL bytes, not page content — this makes re-crawling the same URL deterministically replace the prior crawl regardless of content changes (locked decision from CONTEXT.md)
- Sparse page threshold uses word count (`len(markdown.split()) < CRAWL_MIN_WORDS_PER_PAGE`) matching the config constant (50 words)
- `_crawl()` is a separate coroutine, not inlined in `ingest_url_async()`, so unit tests can mock it cleanly with `AsyncMock`
- Playwright missing-binary error is caught and re-raised with an actionable message (`playwright install chromium`)

## Deviations from Plan

None — plan executed exactly as written. Implementation matched the plan's code spec.

## Issues Encountered

None. The implementation was already scaffolded in the 01-01 bootstrap commit with the full web.py and test_web.py content. All 2 tests pass and the full suite (18 passed, 3 xpassed) exits 0.

## User Setup Required

Web crawling requires Playwright browser binaries. If a real crawl is attempted (not mocked):

```bash
uv run playwright install chromium
```

This is surfaced automatically as a clear error message if Playwright is missing at runtime.

## Next Phase Readiness
- `ingest_url()` / `ingest_url_async()` ready to wire into the pipeline router (01-05)
- All four parser types now complete: PDF (01-02), DOCX/XLSX/CSV (01-03), web (01-04)
- Full ingestion pipeline integration (01-05) can proceed

---
*Phase: 01-document-ingestion*
*Completed: 2026-03-14*

## Self-Check: PASSED
- FOUND: src/business_generator/ingestion/parsers/web.py
- FOUND: tests/test_web.py
- FOUND: .planning/phases/01-document-ingestion/01-04-SUMMARY.md
- Tests: 18 passed, 3 xpassed (full suite green)
