---
gsd_state_version: 1.0
milestone: v1.0
milestone_name: milestone
status: completed
stopped_at: Completed 11-dashboard-ux-gap-closure/11-01-PLAN.md
last_updated: "2026-03-19T15:08:15.844Z"
last_activity: "2026-03-15 — Phase 2 plan 1 complete: IDENTITY-01 satisfied (generate_identity with LiteLLM + ChromaDB)"
progress:
  total_phases: 11
  completed_phases: 11
  total_plans: 38
  completed_plans: 38
  percent: 15
---

# Project State

## Project Reference

See: .planning/PROJECT.md (updated 2026-03-14)

**Core value:** Every analysis is anchored to a company identity summary so the LLM never loses track of who the company is — regardless of blend ratio setting.
**Current focus:** Phase 2 — Company Identity Pin

## Current Position

Phase: 2 of 8 (Company Identity Pin) — IN PROGRESS
Plan: 1 of 3 in current phase (plan 1 complete)
Status: Phase 2 plan 1 complete — ready for plan 2 (identity store + approval)
Last activity: 2026-03-15 — Phase 2 plan 1 complete: IDENTITY-01 satisfied (generate_identity with LiteLLM + ChromaDB)

Progress: [██░░░░░░░░] 15%

## Performance Metrics

**Velocity:**
- Total plans completed: 0
- Average duration: —
- Total execution time: 0 hours

**By Phase:**

| Phase | Plans | Total | Avg/Plan |
|-------|-------|-------|----------|
| - | - | - | - |

**Recent Trend:**
- Last 5 plans: —
- Trend: —

*Updated after each plan completion*
| Phase 01 P04 | 8 | 1 tasks | 2 files |
| Phase 01-document-ingestion P02 | 2 | 1 tasks | 3 files |
| Phase 02-company-identity-pin P02 | 2 | 2 tasks | 2 files |
| Phase 02 P03 | 3 | 2 tasks | 3 files |
| Phase 03-llm-configuration-sdk-api-contract P01 | 3 | 2 tasks | 5 files |
| Phase 03-llm-configuration-sdk-api-contract P02 | 1 | 1 tasks | 1 files |
| Phase 03-llm-configuration-sdk-api-contract P03 | 4 | 2 tasks | 2 files |
| Phase 04-market-data-fetchers P01 | 7 | 2 tasks | 9 files |
| Phase 04-market-data-fetchers P02 | 2 | 2 tasks | 4 files |
| Phase 04-market-data-fetchers P03 | 3 | 2 tasks | 4 files |
| Phase 04-market-data-fetchers P04 | 2 | 1 tasks | 3 files |
| Phase 04-market-data-fetchers P05 | 5 | 1 tasks | 3 files |
| Phase 04-market-data-fetchers P06 | 30 | 2 tasks | 4 files |
| Phase 05-blend-ratio-score-fusion P01 | 4 | 2 tasks | 4 files |
| Phase 05-blend-ratio-score-fusion P02 | 3 | 2 tasks | 3 files |
| Phase 05-blend-ratio-score-fusion P03 | 15 | 2 tasks | 1 files |
| Phase 06-report-generation-citation-grounding P01 | 8 | 2 tasks | 8 files |
| Phase 06-report-generation-citation-grounding P02 | 7 | 2 tasks | 2 files |
| Phase 06-report-generation-citation-grounding P03 | 3 | 2 tasks | 2 files |
| Phase 06-report-generation-citation-grounding P04 | 3 | 2 tasks | 3 files |
| Phase 06-report-generation-citation-grounding P05 | 25 | 3 tasks | 4 files |
| Phase 07-web-dashboard P01 | 4 | 2 tasks | 14 files |
| Phase 07-web-dashboard P02 | 3 | 2 tasks | 2 files |
| Phase 07-web-dashboard P04 | 4 | 2 tasks | 4 files |
| Phase 07-web-dashboard P03 | 4 | 1 tasks | 2 files |
| Phase 07-web-dashboard P05 | 525656 | 1 tasks | 3 files |
| Phase 07-web-dashboard P05 | 30 | 2 tasks | 3 files |
| Phase 08-python-sdk P02 | 5min | 2 tasks | 3 files |
| Phase 08-python-sdk P01 | 8 | 2 tasks | 3 files |
| Phase 08-python-sdk P03 | 3min | 2 tasks | 3 files |
| Phase 08-python-sdk P04 | 4min | 2 tasks | 3 files |
| Phase 08-python-sdk P04 | 10min | 3 tasks | 3 files |
| Phase 09-dashboard-identity-generation P01 | 2min | 2 tasks | 1 files |
| Phase 09-dashboard-identity-generation P02 | 15min | 2 tasks | 2 files |
| Phase 09-dashboard-identity-generation P02 | 15min | 3 tasks | 2 files |
| Phase 10-sse-client-fault-tolerance P01 | 8min | 2 tasks | 2 files |
| Phase 11-dashboard-ux-gap-closure P01 | 18min | 3 tasks | 4 files |

## Accumulated Context

### Decisions

Decisions are logged in PROJECT.md Key Decisions table.
Recent decisions affecting current work:

- [02-01]: generate_identity() is stateless — no SQLite writes; persistence handled by identity/store.py in plan 02-02
- [02-01]: Ollama api_key defaults to 'ollama' string — LiteLLM requires non-None api_key even for local providers
- [02-01]: json.JSONDecodeError and pydantic.ValidationError both map to VALIDATION_ERROR; all other exceptions map to LLM_ERROR
- [02-01]: collection.get(limit=50) uses insertion-order chunk sampling — deterministic; spread sampling deferred

- [Roadmap]: Phase ordering is load-bearing — BLEND-02 (score fusion) requires both retrieval paths (Phases 1 and 4) before merging at Phase 5
- [Roadmap]: IDENTITY-03 (identity pin injection) established in Phase 2 before any prompt templates written in Phase 6
- [Roadmap]: SDK-03 (API contract) placed in Phase 3 — designed before SDK implementation in Phase 8
- [Roadmap]: Phase 4 (market fetchers) parallelizable with Phases 2-3 since it only depends on Phase 1
- [Phase 01-document-ingestion]: doc_id = SHA-256 of start_url bytes (not content) — re-crawl same URL always replaces prior content
- [Phase 01-document-ingestion]: _crawl() coroutine isolated from ingest_url_async() for clean AsyncMock unit testing
- [01-01]: hnsw:space=cosine locked at collection creation — immutable post-creation; Phase 5 score fusion requires cosine
- [01-01]: DB_PATH resolved via __file__ — safe across all cwd launch contexts
- [01-01]: ChromaDB metadata values must never be None — build_metadata() defaults source_url to ''
- [01-01]: tiktoken cl100k_base encoder initialized at module level (not per call — expensive)
- [01-01]: Chunk IDs use format '{doc_id}::chunk::{i}' — stable, deterministic, collision-free
- [Phase 01-02]: fitz.insert_textbox used in PDF test fixtures (not insert_text) — insert_text clips text at right margin causing false scanned-image detection
- [Phase 01-02]: Scanned PDF threshold: total word count < 20 across all pages triggers FAILURE with locked error message
- [01-05]: Extension dispatch table (_EXTENSION_DISPATCH) maps suffix to private handler name string; globals() lookup keeps dispatch extensible without if/elif chains
- [01-05]: URL convenience routing: ingest(path="https://...") auto-redirects to ingest_url — callers do not need to select url= kwarg explicitly
- [01-05]: manager.py is thin — no business logic, only routing and collection management — keeps parsers independently testable
- [Phase 02-02]: Revert-as-insert pattern: revert_to_version() inserts a new approved row copying old data_json — history is append-only, nothing is mutated
- [Phase 02-02]: get_connection() accepts explicit db_path for test isolation — when db_path is passed, always opens a fresh connection (no singleton caching)
- [Phase 02-02]: Approved-only pruning: _prune_old_versions only counts and deletes rows with status='approved'; draft rows are never pruned
- [Phase 02-03]: inject_identity() raises RuntimeError (not returns None) when no approved identity — callers should never silently proceed without identity context
- [Phase 02-03]: manager.py is a thin facade with no business logic — keeps generator and store independently testable while giving downstream phases a stable import surface
- [Phase 02-03]: inject_identity() always returns a new list ([identity_msg] + messages) — never mutates the caller's messages list
- [Phase 03-01]: _PROVIDER_ENV_KEY_MAP maps provider name to env var — ollama intentionally absent (defaults to string 'ollama' in validate)
- [Phase 03-01]: validate_llm_config returns None (not str|None) — raises ConfigError so callers use try/except
- [Phase 03-01]: _call_llm in generator.py keeps fixed max_tokens=500, temperature=0.1 — identity task params, not passed through _build_litellm_kwargs
- [Phase 03-02]: Integration tests import from identity.generator (not manager) — manager.generate_identity does not expose the collection= parameter
- [Phase 03-02]: Ollama test uses imperative pytest.skip() inside body — not a skipif decorator — so pytest does NOT probe localhost:11434 at collection time
- [Phase 03-03]: Analyzer.__init__ checks empty api_key before calling validate_llm_config — validate_llm_config only checks key presence, not empty values
- [Phase 03-03]: analyze() body is raise NotImplementedError('Phase 8 implementation') — Phase 8 fills this in without changing signatures
- [Phase 04-01]: FetchStatus enum serialized to .value string before JSON storage — dataclasses.asdict() preserves enum objects which json.dumps cannot encode
- [Phase 04-01]: fetch_all() all-sources-failed abort check raises RuntimeError — callers must have at least one non-failed source to proceed
- [Phase 04-01]: aiosqlite per-call connect pattern (not persistent singleton) used for v1 simplicity — singleton optimization deferred
- [Phase 04-02]: NewsFetcher._fetch_sync called via asyncio.to_thread — NewsApiClient is sync-only; no async wrapper in newsapi-python
- [Phase 04-02]: RSSFetcher._fetch_one creates new httpx.AsyncClient per URL call — mirrors per-call aiosqlite pattern; connection reuse optimization deferred
- [Phase 04-02]: feedparser.parse wrapped in asyncio.to_thread inside _fetch_one — feedparser is CPU-bound sync; keeps RSSFetcher fully non-blocking
- [Phase 04-02]: All fetcher metadata fields default to empty string not None — ChromaDB metadata cannot store None values
- [Phase 04-03]: StockFetcher uses per-ticker yf.Ticker objects in separate asyncio.to_thread calls — yf.download([list]) is not thread-safe (yfinance#2557)
- [Phase 04-03]: EdgarFetcher set_identity() called at __init__ once — calling per fetch would be redundant; identity is session-scoped
- [Phase 04-03]: EdgarFetcher imports Company and set_identity at module level — required for patch() to intercept calls correctly in tests
- [Phase 04-04]: RedditFetcher uses constructor injection — asyncpraw.Reddit never created inside fetcher, passed from FastAPI lifespan (Phase 7)
- [Phase 04-04]: No asyncpraw import at module level in reddit.py — pure duck typing isolates Streamlit from asyncpraw event loop conflict
- [Phase 04-04]: REDDIT_SUBREDDITS = 'investing+stocks+business+economics+financialindependence' — fixed 5-community string covering core signal domains
- [Phase 04-05]: TrendsFetcher uses download_google_trends_rss (RSS 0.2s path) — not CSV which requires Selenium browser automation; 20s timeout calibrated for RSS not CSV
- [Phase 04-05]: trendspyg.download_google_trends_rss called with include_images=False, include_articles=False — query stored in metadata since RSS returns global trending topics not query-filtered results
- [Phase 04-06]: market_data ChromaDB collection uses hnsw:space=cosine — identical to internal_docs; immutable post-creation; required for Phase 5 score fusion on both collections
- [Phase 04-06]: Chunk IDs for market_data use format {source}::{doc_index}::chunk::{chunk_index} — distinct from internal_docs sha256-prefixed chunk IDs
- [Phase 04-06]: build_source_status_table() iterates canonical _ALL_SOURCES list — missing sources auto-fill as skipped; always returns exactly 6 entries
- [Phase 05-01]: fuse_scores() is a pure function — no ChromaDB calls inside; receives pre-fetched result dicts from query.py
- [Phase 05-01]: Negative fused_scores are valid (anti-correlated chunks, distance > 1.0) — never clamped to [0, 1]
- [Phase 05-01]: _compute_split() returns (0, k) at alpha=0.0 and (k, 0) at alpha=1.0 — caller skips the zero-count collection entirely
- [Phase 05-01]: chunks[:k] trim applied after sort — handles ceil over-fetch where market_n + internal_n may exceed k by 1
- [Phase 05-02]: query_fused() and get_collection_status() co-located in query.py — all ChromaDB calls isolated; fuse_scores() stays pure
- [Phase 05-02]: Empty-market warning emitted via FusedResult.warnings (not Python logging) — dashboard-consumable at API boundary
- [Phase 05-03]: Integration tests use monkeypatching to inject ephemeral ChromaDB collections into query_fused() — avoids on-disk state while exercising the real retrieval path
- [Phase 05-03]: Blend ratio verification done via source_collection field on FusedChunk — confirms it is a retrieval control, not a prompt instruction
- [Phase 06-01]: AnalysisResult.warnings placed after charts_data — field ordering preserves backward-compat since it has a default_factory
- [Phase 06-01]: ReportError inherits directly from Exception — keeps report package self-contained per CONTEXT.md discretion
- [Phase 06-01]: Wave 0 stubs use pytest.mark.skip decorator (not pytest.skip() in body) — visible at collection time without running the function
- [Phase 06-02]: No identity= kwarg passed to inject_identity in builder.py — builder delegates to approved store per Phase 02-03 pattern
- [Phase 06-02]: parse_sections silently discards text before first recognised ## header — LLM preamble does not corrupt sections
- [Phase 06-03]: verify_citations returns [] for no-citation narratives — presence enforcement deferred to generate_report in 06-05
- [Phase 06-03]: Immutable retry via list concatenation — original messages list never mutated across call_with_citation_retry attempts
- [Phase 06-03]: max_retries=2 means 3 total LLM calls before ReportError — per CONTEXT.md locked decision
- [Phase 06-04]: extract_charts implemented all 4 builders in one atomic commit — TDD RED covered all types upfront
- [Phase 06-04]: Reddit ordinal labels ('Post 1', 'Post 2') used as x-axis — no date/published_at in Reddit metadata
- [Phase 06-05]: generate_report auto-upgrades max_tokens to 4000 when config value < 4000 — report generation needs higher token budget than identity task
- [Phase 06-05]: to_markdown omits ## Charts and ## Warnings sections when those lists are empty — avoids blank headers that mislead consumers
- [Phase 06-05]: generate_report lets ReportError propagate uncaught — Phase 8 Analyzer decides retry/abort policy
- [Phase 07-01]: pipeline_runner.py avoids circular import with server.py by serializing StageEvent as inline dict
- [Phase 07-01]: asyncpraw import restricted to backend lifespan only — dashboard/ never imports asyncpraw (Streamlit event loop conflict)
- [Phase 07-01]: history_db uses sqlite3 stdlib (sync) not aiosqlite — Streamlit runs in sync context
- [Phase 07-02]: _translate_error() uses case-insensitive substring matching — returns raw string for unrecognised; empty string passes through unchanged (not sentinel)
- [Phase 07-02]: render_docs_section() uses doc.get('chunks_count', doc.get('total_chunks', '?')) — list_ingested_documents() returns total_chunks not chunks_count
- [Phase 07-04]: run_pipeline yields JSON strings (not StageEvent objects) — avoids circular import with server.py per Phase 07-01 decision
- [Phase 07-04]: server.py event_generator wraps pipeline_runner JSON strings as {'data': event_json} dicts — sse_starlette EventSourceResponse accepts dict with 'data' key
- [Phase 07-04]: Per-source fetch fault tolerance: each of 6 fetch stages has its own try/except; yields failed StageEvent and continues; only aborts when ALL 6 sources fail
- [Phase 07-03]: CompanyIdentity fields adapted to actual model (differentiators/additional_context) — plan interface doc was stale (showed key_markets/founded_year/summary_prose)
- [Phase 07-03]: _identity_fields_from_session() left public so unit tests can import and verify assembly logic independently of Streamlit
- [Phase 07-web-dashboard]: [Phase 07-05]: save_analysis called inside render_main_area after successful stream — avoids double-save when user clicks View from history
- [Phase 07-web-dashboard]: [Phase 07-05]: render_report uses go.Figure(chart_spec_data_dict) with width='stretch' (not use_container_width — deprecated in Streamlit 1.32)
- [Phase 07-05]: save_analysis called inside render_main_area after successful stream — avoids double-save when user clicks View from history
- [Phase 07-05]: render_report uses go.Figure(chart_spec_data_dict) with width='stretch' (not use_container_width — deprecated in Streamlit 1.32)
- [Phase 08-02]: AsyncAnalyzer import guarded with try/except ImportError — Plan 03 adds it to analyzer.py; guard removed then
- [Phase 08-02]: nest_asyncio is a runtime dep (not optional) — Jupyter is first-class use case; avoids extra install friction
- [Phase 08-01]: Wave 0 stubs use xfail(strict=False) for unimplemented features so files are collectable before Plan 03 ships AsyncAnalyzer
- [Phase 08-01]: Imperative pytest.skip() inside test body for Ollama integration — probe does not run at collection time
- [Phase 08-03]: analyze() uses asyncio.iscoroutine() check — mocks return AnalysisResult directly; real calls return coroutine requiring asyncio.run()
- [Phase 08-03]: fetch_all() not used in _run_pipeline — actual signature requires fetchers list; per-source loop chosen to match pipeline_runner.py
- [Phase 08-03]: AsyncAnalyzer try/except guard removed from __init__.py — Plan 03 ships AsyncAnalyzer directly
- [Phase 08-04]: Trusted Publishing (OIDC) used over PYPI_TOKEN in release.yml — avoids long-lived secrets; PYPI_TOKEN option documented as comment fallback
- [Phase 08-04]: release.yml uses environment: pypi for Trusted Publishing OIDC token scoping in GitHub Actions
- [Phase 08-04]: Trusted Publishing (OIDC) used over PYPI_TOKEN in release.yml — avoids long-lived secrets; PYPI_TOKEN option documented as comment fallback
- [Phase 08-04]: release.yml uses environment: pypi for Trusted Publishing OIDC token scoping in GitHub Actions
- [Phase 09-01]: Tests patch generate_identity and compute_diff via string path only — they do not exist in sidebar.py yet
- [Phase 09-01]: Tests use natural assertion failures (not xfail markers) for a clean RED->GREEN story in Plan 02
- [Phase 09-01]: status context manager mocked with __enter__=MagicMock(return_value=status_ctx) to handle with st.status(...) as status: pattern
- [Phase 09-02]: identity_edit_mode checked before identity is None — edit mode must be reachable when get_active() is None after generation (identity not yet stored)
- [Phase 09-02]: _ie_is_first_pin=True stores flag for first-time generation; diff expander skipped when _ie_is_first_pin is True (no prior identity to diff against)
- [Phase 09-02]: identity_edit_mode checked before identity is None — edit mode must be reachable when get_active() is None after generation (identity not yet stored)
- [Phase 09-02]: _ie_is_first_pin=True stores flag for first-time generation; diff expander skipped when _ie_is_first_pin is True (no prior identity to diff against)
- [Phase 10-sse-client-fault-tolerance]: Only stage=error is the terminal failure signal — status=failed on fetch stages is non-fatal per pipeline_runner.py design
- [Phase 10-sse-client-fault-tolerance]: Incomplete streams raise RuntimeError instead of silently returning {} — callers must never proceed on connection drop
- [Phase 11-01]: get_active imported at main_area module top (not inside render_main_area) — allows patch.object interception in tests and matches sidebar.py pattern
- [Phase 11-01]: URL crawl block uses col1 text_input + col2 button (4:1 columns); scheme validation before crawl; st.rerun() after with-block on SUCCESS only
- [Phase 11-01]: help=None when analysis_running=True (even if no identity) — tooltip appears only for missing identity state
- [Phase 11-01]: Test patching for deferred imports: patch.dict(sys.modules) for module-body imports; patch.object(module, name) for module-level names

### Pending Todos

None yet.

### Blockers/Concerns

- [Phase 4]: Google Trends (SIGNAL-06) — trendspyg is community replacement for archived pytrends; stability against Google Trends alpha API (launched July 2025) needs validation during Phase 4 planning. Isolate this fetcher so failure does not block other fetchers.
- [Phase 4]: asyncpraw in FastAPI context — validate that asyncpraw works cleanly inside the FastAPI backend event loop before Phase 4 architecture is finalized (Streamlit has conflicting event loop management).
- [Phase 8]: Ollama end-to-end flow (local embedding + local LLM) has not been validated in this specific stack combination — add integration test to Phase 8.

## Session Continuity

Last session: 2026-03-19T15:02:48.008Z
Stopped at: Completed 11-dashboard-ux-gap-closure/11-01-PLAN.md
Resume file: None
