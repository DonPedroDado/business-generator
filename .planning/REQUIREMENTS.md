# Requirements: Market Trend Analyzer

**Defined:** 2026-03-14
**Core Value:** Every analysis is anchored to a company identity summary so the LLM never loses track of who the company is — regardless of blend ratio setting.

## v1 Requirements

### Document Ingestion

- [x] **INGEST-01**: User can upload PDF documents and receive clear feedback on parse success or failure (silent failures are not acceptable)
- [x] **INGEST-02**: User can upload XLSX/CSV spreadsheets with table-aware parsing that preserves row/column structure
- [x] **INGEST-03**: User can upload DOCX/Word documents
- [x] **INGEST-04**: User can provide a website URL for the tool to crawl and index as internal context
- [x] **INGEST-05**: User can view and manage the list of ingested documents (see what's indexed, remove entries)

### Market Signals

- [x] **SIGNAL-01**: Tool fetches news articles via NewsAPI for queries relevant to the user's question
- [x] **SIGNAL-02**: Tool fetches stock price and financial data via yfinance (no API key required)
- [x] **SIGNAL-03**: Tool fetches Reddit discussions and sentiment via PRAW (free API key required)
- [x] **SIGNAL-04**: Tool fetches SEC filings (10-K, 10-Q) via EDGAR (no API key required)
- [x] **SIGNAL-05**: Tool fetches content from user-provided RSS feed URLs
- [x] **SIGNAL-06**: Tool fetches Google Trends data via trendspyg with graceful degradation if the source is unavailable

### Blend Ratio

- [x] **BLEND-01**: User can set a blend ratio (0–100%) between market signals and internal documents
- [x] **BLEND-02**: Blend ratio is applied at retrieval time using alpha-weighted score fusion (`score = alpha × market_score + (1 - alpha) × internal_score`) — not as a prompt instruction

### Company Identity

- [x] **IDENTITY-01**: Tool auto-generates a company identity summary from uploaded internal documents after ingestion
- [x] **IDENTITY-02**: User can review and edit the auto-generated company identity summary before it is pinned
- [x] **IDENTITY-03**: Company identity summary is injected as an immutable prefix in every LLM prompt, regardless of blend ratio setting

### Analysis & Report

- [x] **REPORT-01**: User can type a strategic question in natural language and receive a complete analysis report
- [x] **REPORT-02**: Report includes narrative analysis with every claim linked to its source document or market signal
- [x] **REPORT-03**: Report includes charts and visual representations of market signal data (e.g., price trends, sentiment over time)
- [x] **REPORT-04**: Source attribution is present on every claim — uncited outputs are not acceptable

### Web Dashboard

- [x] **DASH-01**: User can access all functionality via a web dashboard (Streamlit)
- [x] **DASH-02**: Dashboard includes document upload with per-file ingestion progress and error feedback
- [x] **DASH-03**: Dashboard includes the blend ratio slider that controls retrieval weighting
- [x] **DASH-04**: Dashboard displays the company identity summary with inline edit capability
- [x] **DASH-05**: Dashboard renders the complete report with charts and source links

### Python SDK

- [x] **SDK-01**: Developer can install the tool as a Python package via pip
- [x] **SDK-02**: SDK exposes a structured result object (not raw strings) for analysis queries, enabling downstream programmatic use
- [x] **SDK-03**: SDK has a documented public API contract designed before implementation
- [x] **SDK-04**: Developer can run the full analysis pipeline programmatically (ingest → fetch → blend → report)

### LLM Configuration

- [x] **CONFIG-01**: User can configure OpenAI as the LLM provider (GPT-4o, GPT-4 Turbo, etc.)
- [x] **CONFIG-02**: User can configure Anthropic as the LLM provider (Claude models)
- [x] **CONFIG-03**: User can configure Mistral as the LLM provider
- [x] **CONFIG-04**: User can configure Ollama for fully local/offline LLM inference (no external API calls)

## v2 Requirements

### Interfaces

- **CLI-01**: User can run analyses and ingest documents via a command-line interface
- **API-01**: Tool exposes a REST API for integration into other tools and workflows
- **API-02**: REST API is documented with OpenAPI/Swagger spec

### Quality

- **QUAL-01**: Cross-encoder reranker improves retrieval precision for large document corpora (1K+ documents)
- **QUAL-02**: User can configure the embedding model (fast default vs. domain-specific larger model)

### Automation

- **AUTO-01**: User can schedule recurring analyses (e.g., weekly market briefing on the same question)
- **AUTO-02**: SDK supports batch analysis across multiple questions

## Out of Scope

| Feature | Reason |
|---------|--------|
| Cloud-hosted / managed service | Apache 2.0 open-source only — no SaaS offering |
| Built-in LLM hosting | User always brings their own API key |
| Real-time streaming responses | Breaks report coherence — full report is the right output unit |
| Twitter/X monitoring | API cost is prohibitive for open-source users |
| Multi-user / team collaboration | Local-first single-user tool for v1 |
| Report export to PDF/Word | Deferred — web rendering is sufficient for v1 |

## Traceability

Which phases cover which requirements. Updated during roadmap creation.

| Requirement | Phase | Status |
|-------------|-------|--------|
| INGEST-01 | Phase 1 | Complete |
| INGEST-02 | Phase 1 | Complete |
| INGEST-03 | Phase 1 | Complete |
| INGEST-04 | Phase 11 (gap closure — dashboard URL input) | Complete |
| INGEST-05 | Phase 1 | Complete |
| IDENTITY-01 | Phase 9 (gap closure) | Complete |
| IDENTITY-02 | Phase 9 (gap closure) | Complete |
| IDENTITY-03 | Phase 2 | Complete |
| CONFIG-01 | Phase 3 | Complete |
| CONFIG-02 | Phase 3 | Complete |
| CONFIG-03 | Phase 3 | Complete |
| CONFIG-04 | Phase 3 | Complete |
| SDK-03 | Phase 3 | Complete |
| SIGNAL-01 | Phase 10 (gap closure — dashboard path) | Complete |
| SIGNAL-02 | Phase 10 (gap closure — dashboard path) | Complete |
| SIGNAL-03 | Phase 10 (gap closure — dashboard path) | Complete |
| SIGNAL-04 | Phase 10 (gap closure — dashboard path) | Complete |
| SIGNAL-05 | Phase 10 (gap closure — dashboard path) | Complete |
| SIGNAL-06 | Phase 10 (gap closure — dashboard path) | Complete |
| BLEND-01 | Phase 5 | Complete |
| BLEND-02 | Phase 5 | Complete |
| REPORT-01 | Phase 6 | Complete |
| REPORT-02 | Phase 6 | Complete |
| REPORT-03 | Phase 6 | Complete |
| REPORT-04 | Phase 6 | Complete |
| DASH-01 | Phase 11 (gap closure — all functionality via dashboard) | Complete |
| DASH-02 | Phase 7 | Complete |
| DASH-03 | Phase 7 | Complete |
| DASH-04 | Phase 9 (gap closure) | Complete |
| DASH-05 | Phase 10 (gap closure) | Complete |
| SDK-01 | Phase 8 | Complete |
| SDK-02 | Phase 8 | Complete |
| SDK-04 | Phase 8 | Complete |

**Coverage:**
- v1 requirements: 33 total
- Mapped to phases: 33
- Unmapped: 0
- Pending (gap closure): 2 (INGEST-04, DASH-01 — Phase 11)

---
*Requirements defined: 2026-03-14*
*Last updated: 2026-03-19 — INGEST-04, DASH-01 reset to pending for Phase 11 gap closure*
