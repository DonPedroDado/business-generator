# Milestones

## v1.0 MVP (Shipped: 2026-03-19)

**Phases completed:** 11 phases, 38 plans
**Timeline:** 2026-03-14 → 2026-03-19 (5 days)
**Lines of code:** 5,235 Python | Files changed: 222

**Key accomplishments:**
- Full document ingestion pipeline (PDF, XLSX/CSV, DOCX, URL crawl) with ChromaDB vector store and SHA-256 duplicate detection
- Company identity pin — auto-generated from docs, SQLite-persisted with 3-version history, injected as primacy prefix in every LLM call
- Six-source async market data fetchers (NewsAPI, yfinance, asyncpraw, EDGAR, RSS, Google Trends) with per-source TTL SQLite cache
- Alpha-weighted score fusion at retrieval time: `score = α × market + (1-α) × internal` — controllable blend ratio slider as UX innovation
- Structured report generation with Plotly charts, programmatic citation verification (2-retry hard-reject), and collapsible source panel
- Streamlit dashboard + FastAPI SSE backend + installable Python SDK — all three interfaces shipping together with shared AnalysisResult type

**Git range:** 9ad6272 → fdc1488
**Known gaps (tech debt):** See `.planning/milestones/v1.0-MILESTONE-AUDIT.md`

---

