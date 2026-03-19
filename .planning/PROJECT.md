# Market Trend Analyzer

## What This Is

Market Trend Analyzer is an open-source local-first tool that answers strategic business questions — "Should we expand into Southeast Asia?" — by blending external market signals with a company's own internal documents. Users control a blend ratio slider (0–100% market vs. internal) to produce analysis grounded in both market context and what their company actually does. v1.0 ships with a Streamlit web dashboard, a FastAPI SSE backend, and a Python SDK.

## Core Value

Every analysis is anchored to a company identity summary auto-generated from the user's uploaded documents — so no matter how the blend ratio is set, the LLM never loses track of who the company is and never steers them toward irrelevant directions.

## Requirements

### Validated

- ✓ User can upload PDF documents with clear success/failure feedback — v1.0
- ✓ User can upload XLSX/CSV spreadsheets with row/column-preserving chunking — v1.0
- ✓ User can upload DOCX/Word documents — v1.0
- ✓ User can provide a website URL for crawl and indexing as internal context — v1.0
- ✓ User can view and manage the list of ingested documents — v1.0
- ✓ Tool fetches news articles via NewsAPI — v1.0
- ✓ Tool fetches stock price and financial data via yfinance — v1.0
- ✓ Tool fetches Reddit discussions via asyncpraw (FastAPI backend, not Streamlit process) — v1.0
- ✓ Tool fetches SEC filings (10-K, 10-Q) via EDGAR — v1.0
- ✓ Tool fetches content from user-provided RSS feed URLs — v1.0
- ✓ Tool fetches Google Trends data via trendspyg with graceful degradation — v1.0
- ✓ User can set blend ratio (0–100%) applied at retrieval time via α-weighted score fusion — v1.0
- ✓ Tool auto-generates company identity summary from uploaded documents — v1.0
- ✓ User can review and edit the auto-generated identity before pinning — v1.0
- ✓ Company identity injected as immutable primacy prefix in every LLM prompt — v1.0
- ✓ User can type a strategic question and receive a complete analysis report — v1.0
- ✓ Report includes narrative with every claim linked to its source — v1.0
- ✓ Report includes Plotly charts (price trends, sentiment, etc.) — v1.0
- ✓ Source attribution present on every claim (programmatic citation verification) — v1.0
- ✓ User can access all functionality via Streamlit web dashboard — v1.0
- ✓ Dashboard includes document upload with per-file ingestion progress and error feedback — v1.0
- ✓ Dashboard includes blend ratio slider controlling retrieval weighting — v1.0
- ✓ Dashboard displays company identity with inline edit capability — v1.0
- ✓ Dashboard renders complete report with charts and source links — v1.0
- ✓ Developer can install via pip (Python SDK) — v1.0
- ✓ SDK exposes structured result object (AnalysisResult) for programmatic use — v1.0
- ✓ SDK has documented public API contract — v1.0
- ✓ Developer can run full pipeline programmatically (ingest → fetch → blend → report) — v1.0
- ✓ User can configure OpenAI, Anthropic, Mistral, or Ollama as LLM provider — v1.0

### Active

- [ ] CLI interface for running analyses and ingesting documents (v2)
- [ ] REST API with OpenAPI/Swagger documentation (v2)
- [ ] Cross-encoder reranker for retrieval precision at scale (v2)
- [ ] User-configurable embedding model (v2)
- [ ] Scheduled recurring analyses (v2)
- [ ] Batch analysis across multiple questions (v2)

### Out of Scope

| Feature | Reason |
|---------|--------|
| Cloud-hosted / managed service | Apache 2.0 open-source only — no SaaS offering |
| Built-in LLM hosting | User always brings their own API key |
| Real-time streaming responses | Breaks report coherence — full report is the right output unit |
| Twitter/X monitoring | API cost prohibitive for open-source users |
| Multi-user / team collaboration | Local-first single-user tool |
| Report export to PDF/Word | Web rendering sufficient; deferred to v2 |

## Context

**v1.0 shipped 2026-03-19** — 11 phases, 38 plans, 5 days, 5,235 Python LOC.
Tech stack: ChromaDB (cosine, WAL), SQLite (identity versions + history), LiteLLM (provider-agnostic), Streamlit + FastAPI (SSE), asyncpraw, yfinance, edgartools, trendspyg, crawl4ai.

Known tech debt from v1.0 audit:
- `st.plotly_chart()` called with `width='stretch'` — should be `use_container_width=True`
- `compute_diff` imported in sidebar but never called — re-pin diff expander always shows empty
- `sidebar.py` imports `approve_identity` from `identity.store` directly, bypassing `identity.manager` facade
- `fetch_all()` parallel orchestrator in `fetchers/orchestrator.py` unused — live paths use sequential loop
- `build_source_status_table()` and `to_markdown()` are dead code

## Constraints

- **License**: Apache 2.0 — all components must be compatible
- **Architecture**: Local-first — no required backend cloud services
- **LLM**: Provider-agnostic — must support OpenAI, Anthropic, Mistral at minimum; Ollama for local inference
- **Distribution**: Pure open-source — no paid tier or managed cloud to design around

## Key Decisions

| Decision | Rationale | Outcome |
|----------|-----------|---------|
| Apache 2.0 license | Maximum adoption, permissive for commercial use | ✓ Good |
| Web dashboard + Python SDK for v1 | Dashboard covers non-technical users; SDK covers developers | ✓ Good |
| CLI and REST API deferred | Reduces v1 scope without blocking core value | ✓ Good |
| Company identity auto-generated, not manual | Reduces friction; users review before pinning | ✓ Good |
| Local-first with user-provided API key | Privacy, no infrastructure costs, no vendor lock-in | ✓ Good |
| Blend ratio applied at retrieval time (α-weighted score fusion) | Measurable, verifiable — not a prompt instruction | ✓ Good |
| ChromaDB with hnsw:space=cosine (immutable) | Required for score fusion across both collections | ✓ Good |
| FastAPI SSE backend separate from Streamlit | asyncpraw event loop conflicts with Streamlit; SSE enables live progress | ✓ Good |
| asyncpraw injected via FastAPI lifespan (not created in fetcher) | Isolates Streamlit from asyncpraw event loop | ✓ Good |
| Citation verification with 2-retry hard-reject | Prevents phantom citations; 3 LLM calls max per report | ✓ Good |
| nest_asyncio as runtime dep (not optional) | Jupyter is first-class use case for SDK | ✓ Good |
| Trusted Publishing (OIDC) for PyPI release | Avoids long-lived secrets in CI | ✓ Good |
| manager.py facade pattern (identity) | Stable import surface for downstream phases | ⚠️ Revisit — not adopted by sidebar.py (imports store directly) |
| fetch_all() parallel orchestrator | Built for caching + parallelism | ⚠️ Revisit — unused in live paths; sequential loop used instead |

---
*Last updated: 2026-03-19 after v1.0 milestone*
