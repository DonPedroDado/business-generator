---
phase: 04-market-data-fetchers
plan: 06
subsystem: database
tags: [chromadb, chromadb-cosine, chroma, ingestion, market-data, chunking, fetchers]

# Dependency graph
requires:
  - phase: 04-01
    provides: FetchResult dataclass and FetchStatus enum (base.py)
  - phase: 04-02
    provides: NewsFetcher and RSSFetcher producing FetchResult outputs
  - phase: 04-03
    provides: StockFetcher and EdgarFetcher producing FetchResult outputs
  - phase: 04-04
    provides: RedditFetcher producing FetchResult outputs
  - phase: 04-05
    provides: TrendsFetcher producing FetchResult outputs
  - phase: 01-document-ingestion
    provides: chunk_text() from chunker.py and store_chunks() from store.py (Phase 1 pipeline reused here)

provides:
  - get_or_create_market_data_collection() — cosine ChromaDB collection for market signals
  - ingest_fetch_results() — single entry point FetchResult[] -> chunked storage -> {source: chunks_stored}
  - build_source_status_table() — 6-entry source transparency table for report headers
  - Chunk ID format for market data: "{source}::{doc_index}::chunk::{chunk_index}"
  - Integration test: 6 mocked fetchers -> EphemeralClient market_data collection (all passing)

affects:
  - phase-05-score-fusion
  - phase-06-report-generation
  - phase-08-fastapi-backend

# Tech tracking
tech-stack:
  added: []
  patterns:
    - Cosine ChromaDB collection for market_data mirrors internal_docs collection — Phase 5 score fusion requires cosine on both
    - Chunk metadata strips None values before ChromaDB storage — ChromaDB cannot store None metadata values
    - FetchResult.status gate at ingest entry point — FAILED/SKIPPED contribute 0 chunks without error
    - build_source_status_table() uses canonical _ALL_SOURCES list for stable 6-entry output regardless of which fetchers ran

key-files:
  created:
    - src/business_generator/fetchers/market_ingestion.py
  modified:
    - src/business_generator/ingestion/store.py
    - src/business_generator/fetchers/__init__.py
    - tests/test_fetchers.py

key-decisions:
  - "market_data collection uses hnsw:space=cosine — locked at creation, immutable post-creation; Phase 5 score fusion requires cosine on both collections"
  - "Chunk IDs for market data use format {source}::{doc_index}::chunk::{chunk_index} — distinct from internal_docs chunk IDs which use sha256 doc_id prefix"
  - "Metadata None-stripping done at ingest time (not at fetch time) — {k: v for k, v in doc_meta.items() if v is not None} plus field defaults"
  - "build_source_status_table iterates _ALL_SOURCES canonical list — missing sources auto-fill as skipped/not configured"
  - "ingest_fetch_results returns source: chunks_stored dict for all sources including FAILED/SKIPPED (0 count) — callers always get complete coverage"

patterns-established:
  - "Two-collection pattern: internal_docs (Phase 1) + market_data (Phase 4) both cosine — required for Phase 5 reciprocal rank fusion"
  - "Source-status table: always 6 entries, always same field names (source/status/items/error) — Phase 6 report header contract"
  - "Ingestion entry point takes list[FetchResult] not individual results — batch-oriented, single collection connection"

requirements-completed: [SIGNAL-01, SIGNAL-02, SIGNAL-03, SIGNAL-04, SIGNAL-05, SIGNAL-06]

# Metrics
duration: 30min
completed: 2026-03-15
---

# Phase 4 Plan 06: Market Data Ingestion Pipeline Summary

**market_data ChromaDB collection (cosine) with ingest_fetch_results() routing all 6 FetchResult sources through Phase 1 chunk_text() into a single ChromaDB collection, plus build_source_status_table() for report transparency**

## Performance

- **Duration:** ~30 min
- **Started:** 2026-03-15T14:56:41Z
- **Completed:** 2026-03-15
- **Tasks:** 2 (Task 1: implementation + TDD; Task 2: human verification)
- **Files modified:** 4

## Accomplishments

- Added get_or_create_market_data_collection() to store.py with hnsw:space=cosine — the critical Phase 5 requirement confirmed at human checkpoint
- Built ingest_fetch_results() as the single FetchResult[] -> ChromaDB entry point, reusing chunk_text() from Phase 1 without duplication
- Built build_source_status_table() with canonical 6-source ordering — provides the source transparency row that appears in every Phase 6 report header
- Integration test with EphemeralClient confirms all 6 mocked fetchers land data in market_data collection
- Human checkpoint confirmed: cosine distance property verified, asyncpraw isolation confirmed (zero `import asyncpraw` in src/)

## Task Commits

Each task was committed atomically:

1. **Task 1: market_data collection + ingest_fetch_results pipeline** - `a4fa1cd` (feat + test)
2. **Task 2: Human verification of Phase 4 pipeline** - approved by human (no code commit — verification only)

TDD commits for Task 1:
- `10cc3ed` test(04-06): add failing tests for ingest_fetch_results and build_source_status_table (RED)
- `a4fa1cd` feat(04-06): implement market_data collection + ingest_fetch_results pipeline (GREEN)

**Plan metadata:** this commit (docs: complete plan)

## Files Created/Modified

- `src/business_generator/fetchers/market_ingestion.py` - ingest_fetch_results() and build_source_status_table() — the Phase 4 ingestion entry point
- `src/business_generator/ingestion/store.py` - get_or_create_market_data_collection() appended after existing functions
- `src/business_generator/fetchers/__init__.py` - exports for ingest_fetch_results and build_source_status_table added
- `tests/test_fetchers.py` - 5 unit tests + 1 integration test covering ingest and source-status behavior

## Decisions Made

- market_data collection uses hnsw:space=cosine — locked at creation, immutable; Phase 5 score fusion requires cosine on both internal_docs and market_data
- Chunk IDs use {source}::{doc_index}::chunk::{chunk_index} — distinct namespace from internal_docs {sha256}::chunk::{i} format
- None-stripping at ingest boundary (dict comprehension + field defaults) — ChromaDB cannot store None metadata values
- build_source_status_table() iterates _ALL_SOURCES canonical list (not input results) — missing sources auto-fill as skipped

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered

None.

## User Setup Required

None - no external service configuration required for this plan. (External API keys for individual fetchers documented in prior phase summaries.)

## Next Phase Readiness

Phase 5 (score fusion) prerequisites are met:
- internal_docs collection: cosine, available (Phase 1)
- market_data collection: cosine, available (Phase 4 plan 06)
- Both collections share identical hnsw:space=cosine configuration — Phase 5 reciprocal rank fusion can query both with the same distance semantics

Phase 6 (report generation) prerequisite met:
- build_source_status_table() contract established: list[dict] with keys source/status/items/error, always 6 entries

No blockers. All 6 SIGNAL requirements (SIGNAL-01 through SIGNAL-06) confirmed passing.

---
*Phase: 04-market-data-fetchers*
*Completed: 2026-03-15*
