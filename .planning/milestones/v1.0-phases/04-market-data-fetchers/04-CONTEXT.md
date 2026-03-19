# Phase 4: Market Data Fetchers - Context

**Gathered:** 2026-03-15
**Status:** Ready for planning

<domain>
## Phase Boundary

Build async fetchers for all six market signal sources (NewsAPI, yfinance, Reddit/asyncpraw, SEC EDGAR, RSS, Google Trends) and pipe their output through the Phase 1 chunking + embedding pipeline into a `market_data` ChromaDB collection. Rate limiting, per-source caching, and graceful degradation per source are all in scope. The blend ratio engine (Phase 5) consumes this collection — Phase 4 is the data acquisition layer only.

</domain>

<decisions>
## Implementation Decisions

### Query derivation
- A lightweight LLM call extracts 2-3 search terms from the user's strategic question before fetching starts — silently, no user review gate before fetching begins
- The same 2-3 terms are reused across NewsAPI, Reddit, and Google Trends (no per-fetcher term variation)
- **All fetchers collect data about the market to answer the user's question — not about the user's own company.** "Should we expand into Southeast Asia?" → fetchers pull market data about Southeast Asian markets, not the user's internal business
- For SEC EDGAR and yfinance: LLM separately extracts relevant publicly traded companies/tickers from the question context (e.g., major players in the target market), not the user's own company

### Companies-per-query scope
- The number of companies targeted for SEC and yfinance is **user-configurable**
- Dashboard users: shown as a field on the analysis form alongside the question input (per-analysis control)
- SDK/programmatic users: set via `data/config.json` (e.g., `"max_companies": 3`), default 3
- SEC filing types: 10-K and 10-Q only — 8-K (material event disclosures) excluded in v1

### Cache freshness policy
- Per-source TTLs, hard-coded defaults (not configurable in config.json — avoids bloat):
  - News (NewsAPI): 6 hours
  - Stock prices (yfinance): 1 hour
  - Reddit (asyncpraw): 3 hours
  - SEC filings (edgartools): 7 days (quarterly cadence)
  - Google Trends (trendspyg): 12 hours
  - RSS feeds (feedparser): 3 hours
- Cache key: `query + date` as specified in roadmap
- `force_refresh` flag available to bypass cache: `Analyzer(force_refresh=True)` for SDK users; checkbox on the analysis form for dashboard users

### Graceful degradation
- Analysis **always proceeds** on whatever data was successfully fetched — the only hard block is zero sources returning data
- Source-status table appears in every report header (not just on failure): each source shows ✓ fetched / ✗ failed / skipped with a one-line failure reason — always visible, not buried in logs
- All 6 sources fetched in **full parallel** with per-source timeouts — a slow or failing source does not block others

### Claude's Discretion
- Per-source timeout values (e.g., 10s for stock data, 30s for SEC scraping)
- LLM prompt used for keyword and company extraction from the user's question
- SQLite schema for the response cache (table structure, indexing strategy)
- How asyncpraw is wired into the FastAPI backend event loop (validated concern from STATE.md — do not use in Streamlit process)
- trendspyg failure mode handling (429, API instability) — must not block other fetchers
- Reddit subreddit selection strategy (query-based subreddit search vs. fixed list vs. user-configurable)
- How extracted companies are deduped across LLM extractions for the same question

</decisions>

<specifics>
## Specific Ideas

- The market-focused framing is intentional: "no one cares if [the user's company] is private or not — all these market data fetchers should collect data to answer the user's questions based on the whole market" — fetchers are about market intelligence, not the user's own company profile
- Dashboard shows per-analysis company count field; SDK users control it via config.json — same pattern as blend ratio (Phase 5)
- Source-status table in report header is a transparency-first design — consistent with the citation/attribution philosophy throughout the product

</specifics>

<code_context>
## Existing Code Insights

### Reusable Assets
- `src/business_generator/ingestion/store.py` — `get_client()` singleton, `get_or_create_internal_docs_collection()` pattern. Phase 4 creates `get_or_create_market_data_collection()` following identical structure. **Critical:** must use `hnsw:space="cosine"` — Phase 5 score fusion requires cosine distance on both collections.
- `src/business_generator/ingestion/chunker.py` — Phase 1 chunker (512-token target, 50-token overlap, tiktoken cl100k_base, 20-token minimum, 30% non-ASCII discard). Market data text goes through this same chunker before embedding.
- `src/business_generator/ingestion/pipeline.py` — `IngestResult` / `IngestStatus` dataclass pattern. Phase 4 `FetchResult` / `FetchStatus` should follow same convention.
- `src/business_generator/config_loader.py` — `load_llm_config()` for the keyword extraction LLM call. Use `_build_litellm_kwargs()` directly.
- `src/business_generator/config.py` — `DB_PATH` constant. `CACHE_DB_PATH` (SQLite response cache) should be added here alongside existing path constants.

### Established Patterns
- **Result types as dataclasses**: `@dataclass` + status Enum — apply to `FetchResult`, `SourceStatus`, and the per-fetcher return types
- **Singleton resource clients**: `get_client()` pattern in store.py — SQLite cache connection should use same singleton pattern
- **No silent failures**: every source must return a structured status; partial success is explicit
- **Module-level expensive initializations**: tiktoken encoder at module level (not per call) — apply to any fetcher-level clients

### Integration Points
- `market_data` ChromaDB collection — output of Phase 4, primary input to Phase 5 score fusion alongside `internal_docs`
- `src/business_generator/ingestion/store.py` — add `get_or_create_market_data_collection()` here; Phase 5 imports both collection getters from this module
- Phase 7 dashboard will add: company-count field on analysis form, force_refresh checkbox, source-status display
- Phase 8 SDK will add: `Analyzer(force_refresh=True)` and `max_companies` config.json key

</code_context>

<deferred>
## Deferred Ideas

- Per-source TTL configurability in config.json — v2 candidate if power users request it
- 8-K material event disclosures (SEC) — v2 candidate
- Priority-tiered parallel fetching (fast sources first) — v2 optimization; full parallel is sufficient for v1
- User-editable company list for SEC/yfinance before fetch — v2 candidate if LLM extraction quality is insufficient
- Reddit subreddit configuration by user — deferred; Claude decides subreddit selection strategy in v1

</deferred>

---

*Phase: 04-market-data-fetchers*
*Context gathered: 2026-03-15*
