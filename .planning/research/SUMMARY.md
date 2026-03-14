# Project Research Summary

**Project:** Market Trend Analyzer
**Domain:** Local-first market intelligence — RAG pipeline + web dashboard + Python SDK
**Researched:** 2026-03-14
**Confidence:** MEDIUM-HIGH

## Executive Summary

The Market Trend Analyzer is a local-first, open-source strategic intelligence tool that blends a company's internal documents with real-time external market signals to produce source-attributed analysis reports. Experts in this space build around a dual-index RAG architecture: internal documents and market data are stored in separate vector collections, retrieved independently, and fused using a weighted score at retrieval time — before the LLM is ever involved. This retrieval-time weighting is the technical implementation of the blend ratio slider, the product's core UX innovation, and it must be built correctly from the outset. No existing competitor (AlphaSense, Crayon, Perplexity Deep Research) makes context weighting explicit and user-controllable — this is a genuine differentiator.

The recommended stack centers on FastAPI + LiteLLM + LlamaIndex + ChromaDB with a Streamlit dashboard, all Python. This avoids JavaScript build tooling and keeps the entire product in a single language, matching the target audience of Python developers. LiteLLM handles provider-agnostic LLM calls (OpenAI, Anthropic, Mistral, Ollama) in a single function call, ChromaDB runs embedded with zero server process for the local-first constraint, and Streamlit ships as part of the Python package. The one critical dependency to flag: pytrends was archived in April 2025 and must not be used — the replacement is `trendspyg`.

The two highest-severity risks are architectural. First, implementing the blend ratio as a prompt instruction rather than a retrieval control makes the slider cosmetic — the LLM cannot reliably honor proportional weighting instructions, and this failure mode is only discovered under real usage. Second, generating the company identity summary on every query is slow, expensive, and inconsistent; it must be generated once, persisted to SQLite, and loaded from disk on every request. A third structural risk is document parsing quality: silent ingestion failures from PDFs with complex layouts corrupt the vector index without any error signal, causing the system to appear functional while producing analysis grounded in garbled context.

## Key Findings

### Recommended Stack

The stack is a cohesive Python-only toolchain. FastAPI (0.135.x) provides the async ASGI backend required for streaming LLM responses. LiteLLM (1.82.x) is the correct abstraction for provider-agnostic LLM calls — LangChain is overkill for this use case. LlamaIndex (0.14.x) is preferred over LangChain for document-heavy RAG workloads, with 40% faster retrieval in 2025 benchmarks. ChromaDB (0.6.x, Rust-core rewrite) runs embedded with no separate server process, critical for the local-first constraint. Streamlit (1.55.x) enables the dashboard in pure Python without a JavaScript build step. For document ingestion, pymupdf4llm handles digital PDFs while pdfplumber handles table-heavy financial documents. For market signals: yfinance (free, no key), asyncpraw for Reddit, newsapi-python, feedparser for RSS, edgartools for SEC filings, and trendspyg (NOT pytrends, which is archived).

**Core technologies:**
- FastAPI 0.135.x + Uvicorn: async API server — required for SSE streaming of LLM responses
- LiteLLM 1.82.x: LLM provider abstraction — single call works across OpenAI, Anthropic, Mistral, Ollama
- LlamaIndex 0.14.x: RAG pipeline — retrieval-first design, best fit for document-heavy workloads
- ChromaDB 0.6.x (embedded): local vector store — zero ops, no server process, persists to SQLite
- sentence-transformers 3.x / BAAI/bge-small-en-v1.5: local embedding — no API call required
- Streamlit 1.55.x: web dashboard — Python-native, ships in the Python package, no JS toolchain
- trendspyg 0.3.x: Google Trends replacement — pytrends was archived April 2025, do not use it

### Expected Features

**Must have (table stakes):**
- Multi-format document ingestion (PDF, DOCX, XLSX, CSV) — users assume standard business formats work
- Source attribution on every claim — AlphaSense and Perplexity both do this; uncited AI output is distrusted
- External market signal ingestion (news, SEC, Google Trends, Reddit) — market intelligence without live signals is just document search
- Natural language question interface — post-ChatGPT baseline expectation
- LLM provider-agnostic configuration — lock-in is a dealbreaker for open-source adoption
- Company identity auto-generation and user review — users must approve AI-generated context before it's pinned
- Persistent local analysis history (SQLite) — without this the tool feels disposable
- Report export to Markdown — business users share reports with stakeholders

**Should have (differentiators):**
- Blend ratio slider (retrieval-time, not prompt-based) — no competitor makes this user-controllable; the entire product thesis depends on this working correctly
- Company identity pin (always injected at primacy position in system prompt) — prevents generic analysis that ignores company capabilities
- Explicit source-type labeling (internal vs. external) — builds user trust in blended output
- Local-first privacy guarantee — competitive intelligence is sensitive; cloud tools are blocked in many orgs
- Python SDK with clean `Analyzer` class — developer adoption path; target 5-line hello-world

**Defer (v2+):**
- REST API and CLI interface — explicitly deferred; build after SDK adoption proves demand
- Snapshot/compare analyses over time — requires versioned report storage and diff rendering
- Agentic deep research mode — high hallucination risk; needs strong citation infrastructure first
- Per-source blend weight configuration — only build if users hit limits of the single slider
- Cloud sync / hosted storage — violates local-first guarantee; not compatible with Apache 2.0 model
- User accounts and multi-user workspaces — auth + RBAC is a v3+ feature

### Architecture Approach

The system uses a layered architecture: Interface Layer (Streamlit dashboard + Python SDK) → Orchestration Layer (Query Orchestrator) → dual-path Retrieval (Internal RAG Retriever + Market RAG Retriever + Company Identity Pin Builder) → Storage Layer (two separate ChromaDB collections + SQLite identity store). The key architectural principle is dual-collection separation: internal documents and market data must be stored in separate ChromaDB collections so they can be retrieved independently and fused using the alpha-weighted score fusion formula. Mixing them in a single collection with metadata filters destroys the blend ratio's meaning. The core library lives in `core/`, consumed by both the FastAPI backend and the Python SDK — no business logic in the SDK itself.

**Major components:**
1. Document Ingestion Pipeline — parses PDF/XLSX/DOCX, chunks at structure boundaries, embeds, stores in `internal_docs` ChromaDB collection
2. Market Fetcher Pipeline — async per-source fetchers (news, Reddit, SEC, Trends, stocks), same ingestion pipeline, stores in `market_data` ChromaDB collection
3. Score Fusion Engine (`core/retrieval/score_fusion.py`) — alpha-weighted normalized score fusion: `score = alpha * market_score + (1-alpha) * internal_score`; pure function, fully unit-testable
4. Company Identity Pin Builder + Injector — LLM-assisted summarizer from internal docs, persisted to SQLite, injected at primacy position in every system prompt unconditionally
5. Query Orchestrator — wires blend ratio, identity pin, both retrievers, LLM provider, and report assembler into a single query path
6. FastAPI Backend — exposes orchestrator via HTTP with SSE streaming for report generation
7. Python SDK (`sdk/analyzer.py`) — thin public wrapper over core orchestrator; `Analyzer(config).ask("question")`

### Critical Pitfalls

1. **Blend ratio implemented as prompt instruction** — the slider has no real effect if the retrieval layer still fetches equal context from both pools. Fix: alpha-weighted retrieval fusion must be in `score_fusion.py` before any UI work on the slider. Verify: changing 0% to 100% market ratio must produce measurably different source chunks in retrieved context.

2. **Company identity lost in the middle at high market ratios** — transformer models show a U-shaped attention curve; identity content in the middle of a long context is underweighted by 30%+ (Stanford/MIT, ACL). Fix: pin identity to primacy position (top of system prompt), enforce 500-token max, optionally append a 1-sentence reminder at recency position (end of user message). Verify: run identical query with and without identity block — outputs must differ.

3. **PDF parsing failures silently corrupt the index** — complex PDFs (multi-column, tables, scanned pages) produce garbled chunks that embed without error. Fix: use layout-aware parsing (Unstructured.io or pymupdf4llm), post-parse quality gates (flag chunks under 20 tokens; flag >80% numeric with no headers), reject unsupported formats explicitly. Verify: ingest a 10-K annual report and inspect all chunks for coherence.

4. **External API rate limits blocking real sessions** — compound effect of multiple sources, multiple queries per session triggers 429s under real usage. Fix: session-level request budget, local SQLite/file cache for API responses keyed by query+date, 1 req/sec per provider, graceful degradation (partial report with source-status listing, not hard failure). Verify: 5 sequential multi-source queries with zero 429 errors.

5. **RAG hallucination presented as source-attributed fact** — LLM cites ingested documents but the cited content does not support the claim. Trust damage from even one early instance is severe. Fix: for every cited claim, verify programmatically that the cited chunk was in the retrieved context; show retrieved chunks in a collapsible source panel so users can self-verify. Verify: audit 10 reports and confirm every citation appears in the retrieved context.

## Implications for Roadmap

Based on research, the dependency graph drives a clear build order. Internal RAG + identity (phases 1-4) can be built in parallel with market fetchers (phase 5), merging at score fusion (phase 6). Nothing works until document ingestion works. The blend ratio is meaningless until both retrieval paths exist.

### Phase 1: Foundation — Document Ingestion + Internal RAG
**Rationale:** Every downstream feature depends on this. Document parsing quality must be validated against real business documents (10-K annual reports, XLSX financials) before any other work begins — silent parsing failures corrupt everything downstream.
**Delivers:** Ability to upload PDF/DOCX/XLSX files, chunk and embed them, and retrieve semantically relevant chunks via natural language query. Validated chunking quality.
**Addresses:** Multi-format document ingestion (table stakes), chunking strategy (structure-aware, 400-512 tokens, 50-token overlap), ChromaDB `internal_docs` collection setup.
**Avoids:** Pitfall 3 (silent PDF parsing failures), Pitfall 4 (naive chunking destroying business document context).
**Stack:** pymupdf4llm, pdfplumber, openpyxl, pandas, python-docx, ChromaDB embedded, sentence-transformers, LlamaIndex ingestion pipeline.
**Research flag:** Standard patterns — well-documented RAG ingestion; skip phase research.

### Phase 2: Company Identity Pin
**Rationale:** Requires Phase 1 (docs must be indexed before identity can be generated). Identity generation and storage must be solved before the orchestrator can inject it, and the injection position (primacy) must be enforced from day one — retrofitting is Medium cost.
**Delivers:** LLM-assisted company identity summary generated from ingested docs, user review/edit UI, SQLite persistence, and prompt injection at primacy position with 500-token budget enforced.
**Addresses:** Company identity auto-generation and user review (table stakes), company identity pin (differentiator).
**Avoids:** Pitfall 2 (identity ignored at high market ratios), Anti-pattern 3 (regenerating identity on every query).
**Stack:** LiteLLM for summarization LLM call, SQLite for persistence, Pydantic for identity schema.
**Research flag:** Standard patterns — skip phase research.

### Phase 3: Market Data Fetchers
**Rationale:** Can be developed in parallel with Phases 1-2 (no dependency). Fetchers write to `market_data` ChromaDB collection using the same ingestion pipeline from Phase 1. Rate limiting and caching must be built in from the start — do not defer.
**Delivers:** Async fetchers for RSS/NewsAPI, Reddit (asyncpraw), Google Trends (trendspyg), SEC EDGAR (edgartools), yfinance. Session-level request budget and SQLite response cache. Graceful per-source degradation.
**Addresses:** External market signal ingestion (table stakes), pluggable connector architecture.
**Avoids:** Pitfall 5 (rate limits blocking real sessions), Anti-pattern 5 (blocking event loop with synchronous fetchers).
**Stack:** asyncpraw, newsapi-python, feedparser, edgartools, yfinance, trendspyg, httpx async, ChromaDB `market_data` collection.
**Research flag:** Needs phase research — Google Trends alpha API has opaque quota limits; trendspyg is the replacement for archived pytrends but needs API stability validation; Reddit API rate limits need compound-query testing before this phase is considered complete.

### Phase 4: Blend Ratio + Score Fusion Engine
**Rationale:** Requires both retrieval paths (Phases 1 and 3) to be proven before merging. This is the product's core technical innovation and must be built as retrieval-time weighting — never as a prompt instruction. Score fusion is a pure function that is straightforward to unit-test in isolation.
**Delivers:** `core/retrieval/score_fusion.py` implementing alpha-weighted normalized score fusion. Verified: changing slider from 0% to 100% produces measurably different source chunks. Query Orchestrator wiring identity pin + fused chunks + LLM call into a complete analysis output.
**Addresses:** Blend ratio slider (differentiator), source-type labeling in reports.
**Avoids:** Pitfall 1 (blend ratio as UX theater), Anti-pattern 1 (single mixed vector collection), Anti-pattern 2 (prompt-based blend ratio).
**Stack:** Pure Python score fusion module, LlamaIndex query engines for both collections, LiteLLM for LLM call.
**Research flag:** Standard patterns — retrieval-time alpha weighting is well-documented; score normalization approach confirmed by hybrid search literature.

### Phase 5: Report Generation + Citation Grounding
**Rationale:** Requires Phase 4 (full analysis pipeline must exist before report format can be built). Citation grounding must ship with the first version of report output — not retrofitted. The contradiction-surfacing prompt pattern must be established before the report template is locked.
**Delivers:** Structured report output (narrative + Plotly charts + source citations). Citation grounding verification (every cited chunk confirmed present in retrieved context). Collapsible source panel showing retrieved chunks. Markdown export. Prompt template that surfaces internal vs. external contradictions explicitly.
**Addresses:** Source attribution in reports (table stakes), report rendering (table stakes), export to Markdown (table stakes), context clash handling.
**Avoids:** Pitfall 6 (hallucinated citations presented as fact), Pitfall 8 (context clash producing vague outputs).
**Stack:** Plotly 5.x for charts, structured Pydantic result objects, LiteLLM streaming.
**Research flag:** Standard patterns for Markdown/chart rendering; citation grounding is a custom validation step — no external research needed.

### Phase 6: Web Dashboard
**Rationale:** Requires Phase 5 (working analysis pipeline). Dashboard is a UI layer over a working backend. Streamlit is chosen to avoid JavaScript build tooling. Async processing with progress feedback is required — 30-60 second silent screens kill trust.
**Delivers:** Streamlit dashboard with: drag-and-drop file upload with per-file status, identity review/edit panel, blend ratio slider with live source distribution preview, natural language question input, report display with charts and collapsible citations, analysis history browser.
**Addresses:** Web dashboard (table stakes), async document processing with progress feedback (table stakes), persistent analysis history (table stakes), UX pitfalls (slider feedback, error message translation, source-status listing).
**Avoids:** UX pitfalls documented in PITFALLS.md (silent progress, untranslated error messages, missing source-status in reports).
**Stack:** Streamlit 1.55.x, Plotly 5.x, FastAPI SSE streaming, SQLite for history.
**Research flag:** Standard patterns — Streamlit is well-documented; skip phase research.

### Phase 7: Python SDK
**Rationale:** Built last because the SDK is a thin public wrapper over the same orchestrator the dashboard uses. SDK API contract should be designed before implementation (treat as a separate design exercise), but implementation depends on the orchestrator being stable (Phase 4+). Ergonomics must be validated with a Jupyter notebook unboxing test.
**Delivers:** `Analyzer` class with `ingest()`, `ask()`, `set_blend()`, `get_company_identity()`, `set_company_identity()` methods. 5-line hello-world. Full type hints. Synchronous default with async variant. Jupyter notebook examples shipped in repo.
**Addresses:** Python SDK (differentiator), LLM provider config (table stakes).
**Avoids:** Pitfall 7 (SDK design that blocks adoption — complex constructors, mandatory async, imported submodules).
**Stack:** pyproject.toml + hatchling for packaging, uv for package management, ruff for linting, pytest + pytest-asyncio for tests.
**Research flag:** Standard patterns for Python packaging; SDK ergonomics design is a judgment call — no external research needed.

### Phase Ordering Rationale

- Phase 1 before everything: document ingestion quality gates must be validated on real business documents before any downstream feature is built on top of potentially corrupted embeddings.
- Phase 2 early: identity pin injection position (primacy) must be established before any prompt templates are written — retrofitting adds medium cost and risks trust damage from early testing.
- Phase 3 parallel to Phases 1-2: market fetchers have no dependency on internal RAG; overlap saves wall-clock time.
- Phase 4 after both retrieval paths proven: score fusion is meaningless without both data pools working.
- Phase 5 before UI: report generation with citation grounding ships with v1 output — not retrofitted.
- Phase 6 (dashboard) and Phase 7 (SDK) are both consumers of Phase 4-5; they can be developed in parallel by splitting the team.

### Research Flags

Phases needing deeper research during planning:
- **Phase 3 (Market Fetchers):** Google Trends alpha API (launched July 2025) has opaque quotas; trendspyg stability vs. the official API should be re-evaluated when Phase 3 planning begins. Reddit API compound rate limit behavior needs empirical testing before architecture is finalized. SEC EDGAR XBRL parsing complexity may warrant a dedicated spike.

Phases with standard patterns (skip research-phase):
- **Phase 1 (Document Ingestion):** LlamaIndex + ChromaDB RAG ingestion is extensively documented with confirmed integration packages.
- **Phase 2 (Company Identity):** LLM summarization + SQLite persistence is a standard pattern.
- **Phase 4 (Score Fusion):** Alpha-weighted retrieval fusion is confirmed by hybrid search literature (RRF, BM25+HNSW patterns).
- **Phase 5 (Report Generation):** Plotly + Streamlit rendering and Markdown export are well-documented.
- **Phase 6 (Dashboard):** Streamlit patterns are well-documented.
- **Phase 7 (SDK):** Python packaging with hatchling + pyproject.toml is standard.

## Confidence Assessment

| Area | Confidence | Notes |
|------|------------|-------|
| Stack | HIGH | Core libraries confirmed against PyPI release dates (LiteLLM 1.82.1 released 2026-03-10, LlamaIndex 0.14.16 released 2026-03-10). Version compatibility matrix verified. pytrends archival confirmed. trendspyg as replacement confirmed via WebSearch (MEDIUM on replacement stability). |
| Features | MEDIUM-HIGH | Competitor feature analysis grounded in current product research (AlphaSense, Crayon, Perplexity). Blend ratio UX is novel with no direct comps — confidence on differentiation is HIGH, confidence on exact UX implementation is MEDIUM. |
| Architecture | HIGH | Dual-collection vector store pattern and retrieval-time alpha weighting are confirmed by hybrid search literature. Three implementation approaches compared; retrieval-time weighting is the clear recommendation. Prompt structure and data flows are specific and verifiable. |
| Pitfalls | MEDIUM-HIGH | "Lost in the middle" attention degradation is confirmed by Stanford/MIT ACL paper. Chunking benchmarks referenced (512-token recursive at 69% accuracy, Feb 2026). Rate limit and parsing failure pitfalls are inferred from pattern research rather than empirical testing on this specific stack combination. |

**Overall confidence:** MEDIUM-HIGH

### Gaps to Address

- **trendspyg stability:** pytrends was archived April 2025; trendspyg is the community replacement but has less production history. During Phase 3 planning, validate trendspyg against the Google Trends alpha API (available July 2025) and decide which to use as primary vs. fallback.
- **Ollama integration testing:** LiteLLM supports Ollama via `model="ollama/mistral"` pattern, but end-to-end flow (local embedding + local LLM via Ollama) has not been validated in this specific stack combination. Add an Ollama integration test to Phase 7 (SDK).
- **Reranker threshold for cross-encoder:** PITFALLS.md identifies a cross-encoder reranker (`cross-encoder/ms-marco-MiniLM-L-6-v2`) as the fix for context window crowding at 1K+ documents. The threshold for when to add this is unspecified — flag for Phase 4 implementation to set a document count trigger.
- **asyncpraw in Streamlit context:** Streamlit has its own event loop management that can conflict with asyncio. Validate that asyncpraw works cleanly inside the FastAPI backend (not the Streamlit process) before Phase 3 finalizes the fetcher architecture.

## Sources

### Primary (HIGH confidence)
- PyPI release data — FastAPI 0.135.x, LiteLLM 1.82.1 (2026-03-10), LlamaIndex 0.14.16 (2026-03-10), ChromaDB 0.6.3 (Jan 2025), asyncpraw 7.7.1
- Stanford / MIT Press ACL — "Lost in the Middle: How Language Models Use Long Contexts" (attention degradation, U-shaped curve)
- LlamaIndex official docs — LlamaIndex vs LangChain retrieval benchmarks (40% faster retrieval, 2025)
- FastAPI JetBrains survey — 38% Python developer adoption in 2025

### Secondary (MEDIUM confidence)
- WebSearch — pytrends archived April 2025; trendspyg as replacement
- WebSearch — LlamaIndex 40% faster retrieval vs LangChain (2025 benchmarks)
- WebSearch — ChromaDB vs LanceDB vs Qdrant local deployment comparison
- WebSearch — pymupdf4llm 0.12s extraction benchmark (2025 comparison)
- Firecrawl / Unstructured.io / LangCopilot — chunking strategies (512-token recursive at 69% accuracy, Feb 2026)
- Gartner Peer Insights / Guideflow — market intelligence competitor feature landscape
- Advanced RAG: Reciprocal Rank Fusion (Feb 2026) — score fusion implementation pattern
- Google Search Central — Google Trends API alpha (launched July 2025)
- dasroot.net — Python packaging best practices 2026 (hatchling + pyproject.toml)

### Tertiary (LOW confidence — needs validation during implementation)
- trendspyg 0.3.x — replacement for pytrends; community-maintained, less production history than pytrends had
- Google Trends alpha API quota limits — opaque; empirical testing required

---
*Research completed: 2026-03-14*
*Ready for roadmap: yes*
