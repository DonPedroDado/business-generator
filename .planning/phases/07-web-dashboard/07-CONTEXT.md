# Phase 7: Web Dashboard - Context

**Gathered:** 2026-03-15
**Status:** Ready for planning

<domain>
## Phase Boundary

Build a Streamlit web dashboard exposing the full analysis pipeline: document upload, company identity display/edit, blend ratio control, question input with streaming analysis progress, and report display with Plotly charts. Backed by a FastAPI SSE streaming backend. Also includes persistent analysis history (SQLite). Config setup remains hand-edited JSON — no settings UI.

</domain>

<decisions>
## Implementation Decisions

### App layout structure
- **Sidebar + main content** layout — sidebar holds document management and company identity; main area holds the blend ratio slider, question input, and report output
- **Sidebar contains:** Documents section (upload + file list) and Company Identity section (summary text + edit button)
- **Main area contains:** Blend ratio slider with live preview, question input, Run Analysis button, and report output below
- **Analysis history** lives as a collapsible "Past Analyses" section at the bottom of the sidebar
- **Report output** appears below the question form on the same page — it pushes down after submission, no navigation needed

### Analysis progress UX
- **Stage log — step-by-step**: live scrolling log showing each stage as it completes with timing, e.g.:
  ```
  ✔ Fetching news articles (NewsAPI)         2.1s
  ◆ Fetching stock data (yfinance)...
  ○ Fetching Reddit sentiment
  ○ SEC filings
  ○ Blending results
  ○ Generating report
  ```
- **Failures appear inline in the stage log**: e.g., `✗ NewsAPI failed: invalid API key`. Partial results from other stages still proceed and display
- **Blend ratio source distribution preview is live**: as user drags the slider, a text preview updates ("Est. ~14 market / ~6 internal signals") — uses retrieval counts from previous queries as reference

### History browser
- **History entry shows**: question (truncated), date, and blend ratio — e.g., "Should we expand into SEA? · 2026-03-15 · 70% market"
- **Clicking an entry** loads the saved report in the main area; question and blend ratio are pre-filled in the form above
- **Available actions**: View (loads report) + Re-run (re-submits same question + blend ratio with fresh data) + Delete

### Visual style
- **Streamlit default theme** with light customization only — custom colors for key UI moments: active blend slider highlight, status symbols in the stage log (✔/◆/✗/○), and warning banners
- **Blend ratio slider** styled with labeled endpoints ("Market ← → Internal") and live percentage text below: "70% market / 30% internal"
- **Warnings** (e.g., `AnalysisResult.warnings`) render as `st.warning()` yellow banners above the report section — prominent, non-blocking

### Claude's Discretion
- Exact Streamlit layout within sidebar sections (expanders vs flat sections)
- Specific colors for the stage log status symbols
- How the live source distribution estimate is calculated (simple proportional estimate is fine)
- SQLite schema for analysis history storage
- Exact field truncation length for history list entries
- Whether the Re-run action prompts for confirmation or runs immediately

</decisions>

<specifics>
## Specific Ideas

- The stage log pattern (✔/◆/○/✗) mirrors the GSD workflow visual style — familiar to the developer; clean for end users
- "Past Analyses" at the bottom of the sidebar keeps the primary workflow uncluttered while still accessible on the same page
- Blend ratio slider labeled "Market ← → Internal" makes the directional semantics explicit without requiring the user to read documentation
- Phase 6 contract: `ChartSpec.data = fig.to_dict()` — Phase 7 calls `go.Figure(chart_spec.data)` directly, no chart redesign needed
- Phase 6 contract: `AnalysisResult.warnings` is already typed `list[str]` — iterate and emit one `st.warning()` per entry above the report

</specifics>

<code_context>
## Existing Code Insights

### Reusable Assets
- `src/business_generator/analyzer.py` — `Analyzer`, `AnalysisResult`, `SourceRef`, `ChartSpec` — the dashboard calls `Analyzer.analyze(question)` and renders the result
- `src/business_generator/report/__init__.py` — `generate_report()` is the Phase 6 pipeline entry point, called by `Analyzer.analyze()` in Phase 8; Phase 7 goes through `Analyzer`
- `src/business_generator/identity/store.py` — identity CRUD; Phase 7 identity panel reads/writes approved identity via store
- `src/business_generator/ingestion/manager.py` — `ingest()` entry point for document upload; `list_documents()` / `remove_document()` for document management sidebar
- `src/business_generator/config_loader.py` — `load_config()` reads `data/config.json`; dashboard writes config changes directly to that file per Phase 3 decision

### Established Patterns
- All ChromaDB calls return `IngestResult` / `FusedResult` with `.warnings: list[str]` — consistent pattern for surfacing non-fatal issues to the UI layer
- `FusedResult.warnings` and `AnalysisResult.warnings` use the same list-of-strings contract — Phase 7 renders them uniformly as `st.warning()` banners
- Phase 4 decision: asyncpraw must run inside the FastAPI backend event loop (not the Streamlit process) — the FastAPI SSE backend is load-bearing for this reason

### Integration Points
- FastAPI SSE backend receives analysis requests from Streamlit, runs the full pipeline (fetch → blend → report), streams stage events back to the Streamlit SSE client
- Streamlit `st.sidebar` for documents + identity + history; `st` main area for blend slider + question + report
- Analysis history backed by SQLite (separate from ChromaDB) — stored in `data/` alongside `config.json`

</code_context>

<deferred>
## Deferred Ideas

None — discussion stayed within phase scope.

</deferred>

---

*Phase: 07-web-dashboard*
*Context gathered: 2026-03-15*
