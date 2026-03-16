# Roadmap: Market Trend Analyzer

## Overview

Build a local-first market intelligence tool in eight focused phases. Phases 1-3 establish the foundational infrastructure (document ingestion, company identity pin, LLM configuration + SDK API contract) that everything downstream depends on. Phase 4 adds market data fetchers in the second retrieval path. Phase 5 merges both paths through the score fusion engine — the product's core technical innovation. Phases 6-8 assemble the output layer (report generation), the primary interface (web dashboard), and the developer distribution channel (Python SDK).

## Phases

**Phase Numbering:**
- Integer phases (1, 2, 3): Planned milestone work
- Decimal phases (2.1, 2.2): Urgent insertions (marked with INSERTED)

Decimal phases appear between their surrounding integers in numeric order.

- [x] **Phase 1: Document Ingestion** - Upload and index internal business documents with validated chunking quality
- [x] **Phase 2: Company Identity Pin** - Auto-generate, review, persist, and inject the company identity summary (completed 2026-03-15)
- [x] **Phase 3: LLM Configuration + SDK API Contract** - Wire provider-agnostic LLM support and design the public SDK contract before implementation (completed 2026-03-15)
- [ ] **Phase 4: Market Data Fetchers** - Async multi-source market signal ingestion with rate limiting and graceful degradation
- [x] **Phase 5: Blend Ratio + Score Fusion** - Retrieval-time alpha-weighted score fusion wiring both data pools into the query orchestrator (completed 2026-03-15)
- [x] **Phase 6: Report Generation + Citation Grounding** - Structured reports with charts, source attribution, and programmatic citation verification (completed 2026-03-15)
- [x] **Phase 7: Web Dashboard** - Streamlit dashboard exposing the full analysis pipeline with progress feedback and analysis history (completed 2026-03-16)
- [ ] **Phase 8: Python SDK** - Installable Python package with clean public API, full type hints, and Jupyter notebook examples

## Phase Details

### Phase 1: Document Ingestion
**Goal**: Users can upload business documents of any standard format and trust that the indexed content is coherent and retrievable
**Depends on**: Nothing (first phase)
**Requirements**: INGEST-01, INGEST-02, INGEST-03, INGEST-04, INGEST-05
**Success Criteria** (what must be TRUE):
  1. User can upload a PDF (including a complex 10-K annual report) and receive clear success or failure feedback — no silent ingestion
  2. User can upload an XLSX or CSV file and the indexed content preserves row/column structure (not flattened text)
  3. User can upload a DOCX file and its content is indexed and retrievable
  4. User can provide a website URL and its crawled content is indexed as internal context
  5. User can view the list of ingested documents and remove individual entries
**Plans**: 5 plans

Plans:
- [x] 01-01-PLAN.md — Project scaffold: pyproject.toml, uv setup, ChromaDB store, IngestResult contract, quality gate, test stubs
- [x] 01-02-PLAN.md — PDF ingestion: pymupdf4llm + pdfplumber tables, scanned-PDF detection, partial parse warnings
- [x] 01-03-PLAN.md — XLSX/CSV + DOCX ingestion: row-by-row header-prepend chunking, paragraph+table extraction
- [x] 01-04-PLAN.md — Web crawl ingestion: crawl4ai BFS depth-2 same-domain, sparse-page JS detection
- [x] 01-05-PLAN.md — Document manager: ingest() dispatcher, list_ingested_documents(), remove_document(), human verify

### Phase 2: Company Identity Pin
**Goal**: Every analysis is anchored to a company identity summary that the user has reviewed and approved — never regenerated per query
**Depends on**: Phase 1
**Requirements**: IDENTITY-01, IDENTITY-02, IDENTITY-03
**Success Criteria** (what must be TRUE):
  1. After document ingestion, the tool auto-generates a company identity summary using an LLM call over the indexed documents
  2. User can read, edit, and approve the auto-generated identity summary before it is pinned
  3. The pinned identity summary appears as an immutable prefix in every LLM prompt at the primacy position — visible in debug output
  4. The identity summary persists to SQLite and is loaded from disk on every subsequent request (not regenerated)
**Plans**: 3 plans

Plans:
- [ ] 02-01-PLAN.md — Identity contracts + generator: CompanyIdentity model, IdentityResult types, LiteLLM call over ChromaDB chunks, test stubs
- [ ] 02-02-PLAN.md — SQLite persistence: identity_versions store, approve/prune/revert, version history (last 3), diff computation
- [ ] 02-03-PLAN.md — Prompt injection + manager: render_prose(), primacy-position inject_identity(), public manager API for Phases 3+

### Phase 3: LLM Configuration + SDK API Contract
**Goal**: Any supported LLM provider works end-to-end and the public SDK contract is locked before implementation begins
**Depends on**: Phase 2
**Requirements**: CONFIG-01, CONFIG-02, CONFIG-03, CONFIG-04, SDK-03
**Success Criteria** (what must be TRUE):
  1. User can configure OpenAI (GPT-4o, GPT-4 Turbo) as the LLM provider via a config file or environment variable
  2. User can configure Anthropic (Claude models) as the LLM provider with the same config structure
  3. User can configure Mistral as the LLM provider with the same config structure
  4. User can configure Ollama for fully local inference — no external API calls leave the machine
  5. The public SDK API contract (`Analyzer` class methods, parameters, return types) is documented and approved before any SDK code is written
**Plans**: 3 plans

Plans:
- [ ] 03-01-PLAN.md — config_loader.py: provider-matched env var resolution, ConfigError, validate_llm_config, refactor generator.py, unit tests
- [ ] 03-02-PLAN.md — Provider integration tests: real API round-trips per provider, skip-unless-key pattern, Ollama imperative skip
- [ ] 03-03-PLAN.md — Analyzer SDK stub: AnalysisResult/SourceRef/ChartSpec dataclasses, Analyzer class stub, contract tests

### Phase 4: Market Data Fetchers
**Goal**: The tool can pull live market signals from all six sources with rate limiting, caching, and graceful degradation per source
**Depends on**: Phase 1 (uses same ingestion pipeline for `market_data` collection)
**Requirements**: SIGNAL-01, SIGNAL-02, SIGNAL-03, SIGNAL-04, SIGNAL-05, SIGNAL-06
**Success Criteria** (what must be TRUE):
  1. Tool fetches news articles via NewsAPI and indexes them into the `market_data` ChromaDB collection
  2. Tool fetches stock price and financial data via yfinance without requiring an API key
  3. Tool fetches Reddit discussions and sentiment via asyncpraw — running inside the FastAPI backend, not the Streamlit process
  4. Tool fetches SEC filings (10-K, 10-Q) via edgartools and indexes extracted text
  5. Tool fetches content from user-provided RSS feed URLs via feedparser
  6. Tool fetches Google Trends data via trendspyg and degrades gracefully (partial report with source-status listing) if the source is unavailable or rate-limited
**Plans**: 6 plans

Plans:
- [ ] 04-01-PLAN.md — Fetcher base infrastructure: BaseFetcher ABC, FetchResult/FetchStatus, aiosqlite cache with per-source TTLs, fetch_all() parallel orchestrator, keyword_extractor, Wave 0 test stubs
- [ ] 04-02-PLAN.md — News + RSS fetchers: NewsFetcher (newsapi-python) + RSSFetcher (httpx + feedparser)
- [ ] 04-03-PLAN.md — Financial fetchers: StockFetcher (yfinance per-ticker) + EdgarFetcher (edgartools 10-K/10-Q)
- [ ] 04-04-PLAN.md — Reddit fetcher: RedditFetcher with injected asyncpraw instance, compound rate limit test
- [ ] 04-05-PLAN.md — Google Trends fetcher: TrendsFetcher with 20s timeout and all-exception degradation
- [ ] 04-06-PLAN.md — Market ingestion pipeline: ingest_fetch_results(), market_data collection, build_source_status_table(), human verification checkpoint

### Phase 5: Blend Ratio + Score Fusion
**Goal**: The blend ratio slider produces measurably different retrieved context at every setting — not a prompt instruction, a retrieval control
**Depends on**: Phase 2 (identity pin), Phase 3 (LLM provider), Phase 4 (market data collection)
**Requirements**: BLEND-01, BLEND-02
**Success Criteria** (what must be TRUE):
  1. User can set a blend ratio from 0% to 100% between market signals and internal documents
  2. Setting the ratio to 0% market / 100% internal produces retrieved chunks that are exclusively from the `internal_docs` collection — verifiable in source panel
  3. Setting the ratio to 100% market / 0% internal produces retrieved chunks that are exclusively from the `market_data` collection — verifiable in source panel
  4. At intermediate settings (e.g., 70/30), the source distribution of retrieved chunks reflects the alpha weight within a measurable margin
  5. The query orchestrator wires identity pin + fused chunks + LLM call into a complete end-to-end analysis output
**Plans**: 3 plans

Plans:
- [ ] 05-01-PLAN.md — Score fusion contracts + pure function: FusedChunk/FusedResult dataclasses, RetrievalError, fuse_scores() with Wave 0 test stubs
- [ ] 05-02-PLAN.md — ChromaDB orchestration: query.py with query_fused() proportional split, empty-collection fallback, get_collection_status()
- [ ] 05-03-PLAN.md — Integration tests + human verify: end-to-end blend ratio verification at alpha=0.0, 0.7, 1.0

### Phase 6: Report Generation + Citation Grounding
**Goal**: Every analysis produces a structured report where every claim is traceable to a source chunk present in the retrieved context
**Depends on**: Phase 5
**Requirements**: REPORT-01, REPORT-02, REPORT-03, REPORT-04
**Success Criteria** (what must be TRUE):
  1. User can type a strategic question in natural language and receive a complete analysis report
  2. Every claim in the narrative is linked to its source — either an internal document chunk or a named market signal
  3. Report includes Plotly charts for quantitative market signal data (price trends, sentiment over time, etc.)
  4. Every citation is programmatically verified to appear in the retrieved context — uncited outputs and phantom citations are rejected
  5. A collapsible source panel shows retrieved chunks so users can self-verify any claim
**Plans**: 5 plans

Plans:
- [ ] 06-01-PLAN.md — Report schema + Wave 0 test stubs: add AnalysisResult.warnings field, create report package skeleton with ReportError, all 5 test stub files
- [ ] 06-02-PLAN.md — Prompt builder + section parser: build_report_messages (numbered chunks, labels, contradiction instruction), parse_sections, build_source_refs
- [ ] 06-03-PLAN.md — Citation grounding verifier: extract_citation_indices, verify_citations, call_with_citation_retry with 2-retry hard-reject
- [ ] 06-04-PLAN.md — Chart extractor + plotly dep: extract_charts for stock/sentiment/trends/EDGAR, ChartSpec.data = fig.to_dict()
- [ ] 06-05-PLAN.md — Markdown export + generate_report facade: to_markdown serializer, generate_report() wiring all submodules, human verify checkpoint

### Phase 7: Web Dashboard
**Goal**: All functionality is accessible via a Streamlit dashboard with progress feedback, inline identity editing, and persistent analysis history
**Depends on**: Phase 6
**Requirements**: DASH-01, DASH-02, DASH-03, DASH-04, DASH-05
**Success Criteria** (what must be TRUE):
  1. User can access the full tool via a web dashboard (Streamlit) launched with a single command
  2. Document upload shows per-file ingestion progress and translates parse errors into plain-language feedback
  3. The blend ratio slider updates a live source distribution preview before a query is submitted
  4. The company identity summary is displayed with inline edit capability and a re-pin confirmation step
  5. The complete report renders in the dashboard with Plotly charts, source links, and a collapsible citation panel
**Plans**: 5 plans

Plans:
- [ ] 07-01-PLAN.md — Scaffold: __main__.py two-process launcher, FastAPI backend skeleton, Streamlit app shell, SSE client, history_db, Wave 0 test stubs
- [ ] 07-02-PLAN.md — Document upload sidebar: file uploader with per-file status, plain-language error translation, ingested documents list with Remove
- [ ] 07-03-PLAN.md — Identity panel: display active identity, inline edit all fields, two-step re-pin confirmation via approve_identity()
- [ ] 07-04-PLAN.md — Analysis UI: blend ratio slider with live preview, question form, SSE consumer with live stage log, real pipeline_runner wiring
- [ ] 07-05-PLAN.md — Report display + history: render_report() with Plotly charts + citation panel, render_history_section(), app.py wiring, human verify

### Phase 8: Python SDK
**Goal**: Developers can install the package via pip and run a full analysis pipeline in five lines — with the same result object the dashboard uses
**Depends on**: Phase 6 (stable orchestrator and report schema), Phase 3 (API contract designed)
**Requirements**: SDK-01, SDK-02, SDK-04
**Success Criteria** (what must be TRUE):
  1. Developer can install the package with `pip install market-trend-analyzer` (or equivalent) and import `Analyzer`
  2. Developer can run the full pipeline (ingest → fetch → blend → report) in fewer than 10 lines of Python
  3. The `analyze()` method returns a structured result object (not a raw string) with typed fields for narrative, citations, chart data
  4. SDK works with all four LLM providers configured in Phase 3, including Ollama for fully local inference
  5. Jupyter notebook example in the repo runs end-to-end without modification
**Plans**: 6 plans

Plans:
- [ ] 08-01: Package structure — pyproject.toml with hatchling, pip-installable with correct entry points, ruff linting, pytest setup
- [ ] 08-02: `Analyzer` class — thin public wrapper over core orchestrator, `ingest()`, `ask()`, `set_blend()`, `get_company_identity()`, `set_company_identity()` per Phase 3 API contract
- [ ] 08-03: Type hints + result objects — full type annotations on all public methods, Pydantic result objects propagated from Phase 6 schema
- [ ] 08-04: Async variant + Ollama integration test — synchronous default wrapping async internals, async variant for advanced use, end-to-end Ollama test
- [ ] 08-05: Jupyter notebook examples — hello-world notebook (5-line ingest + ask), advanced blend ratio notebook, shipped in `examples/` directory

## Progress

**Execution Order:**
Phases execute in numeric order: 1 → 2 → 3 → 4 → 5 → 6 → 7 → 8

Note: Phase 4 (Market Fetchers) has no dependency on Phases 2-3 beyond Phase 1. If parallelizing, Phase 4 can begin after Phase 1 completes.

| Phase | Plans Complete | Status | Completed |
|-------|----------------|--------|-----------|
| 1. Document Ingestion | 5/5 | Complete | 2026-03-14 |
| 2. Company Identity Pin | 3/3 | Complete   | 2026-03-15 |
| 3. LLM Configuration + SDK API Contract | 3/3 | Complete   | 2026-03-15 |
| 4. Market Data Fetchers | 5/6 | In Progress|  |
| 5. Blend Ratio + Score Fusion | 3/3 | Complete   | 2026-03-15 |
| 6. Report Generation + Citation Grounding | 5/5 | Complete   | 2026-03-15 |
| 7. Web Dashboard | 5/5 | Complete   | 2026-03-16 |
| 8. Python SDK | 0/5 | Not started | - |
