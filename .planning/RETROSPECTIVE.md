# Project Retrospective

*A living document updated after each milestone. Lessons feed forward into future planning.*

## Milestone: v1.0 — MVP

**Shipped:** 2026-03-19
**Phases:** 11 | **Plans:** 38 | **Timeline:** 5 days (2026-03-14 → 2026-03-19)

### What Was Built

- Full document ingestion pipeline (PDF, XLSX/CSV, DOCX, URL crawl) with ChromaDB vector store and SHA-256 dedup
- Company identity pin — auto-generated, SQLite-persisted with 3-version history, primacy-position LLM injection
- Six-source async market data fetchers with per-source TTL SQLite cache (NewsAPI, yfinance, asyncpraw, EDGAR, RSS, Google Trends)
- Alpha-weighted score fusion at retrieval time — measurable blend ratio, not a prompt instruction
- Structured report generation with Plotly charts, 2-retry citation verification, and collapsible source panel
- Streamlit + FastAPI SSE backend + Python SDK — three interfaces sharing the same AnalysisResult type

### What Worked

- **Wave-based TDD (Wave 0 stubs → RED → GREEN)**: Writing stub tests in Wave 0 before implementation made the GREEN phase mechanical and predictable. Zero ambiguity about what "done" meant.
- **Phase ordering discipline**: Locking the score fusion contract (cosine metric, collection schema) in Phase 1/4 before Phase 5 fusion prevented later rework. Load-bearing ordering paid off.
- **asyncpraw injection via FastAPI lifespan**: Isolating asyncpraw from Streamlit process (constructor injection, no module-level import in fetcher) solved an event loop conflict before it became a problem.
- **manager.py facade pattern**: Designing the public import surface (identity.manager) before downstream phases consumed it was the right instinct — even if not fully enforced in practice.
- **Decimal phase numbering for gap closure**: Phases 9, 10, 11 were inserted post-audit without renumbering. The integer/decimal convention made intent clear in the roadmap.

### What Was Inefficient

- **manager.py facade not enforced**: sidebar.py imports `approve_identity` directly from `identity.store` despite the manager contract. Phase 2 established the facade; Phases 7/9/11 didn't check.
- **fetch_all() parallel orchestrator unused**: Built a caching + parallel fetch orchestrator in Phase 4 that live code paths never call — sequential loop in pipeline_runner.py was written independently. Dead code on day 1.
- **ROADMAP.md phase checkboxes**: Phase 4 showed as `[ ]` in the roadmap despite being complete — status tracking in ROADMAP.md drifted from actual execution state.
- **compute_diff imported but never wired**: compute_diff was imported in sidebar.py but never called — the re-pin diff expander always shows empty. A simple integration gap missed during Phase 9 implementation.

### Patterns Established

- **Audit before milestone completion**: Running `/gsd:audit-milestone` before closing exposed 4 integration gaps (9, 10, 11 were gap-closure phases). Audit-then-close is the right sequence.
- **FetchResult / IngestResult pattern**: Consistent status enum + dataclass mirroring across ingestion and fetching layers made cross-phase integration predictable.
- **Empty string defaults for ChromaDB metadata**: ChromaDB cannot store None values. Establishing `build_metadata()` with empty-string defaults in Phase 1 propagated cleanly through all 6 fetchers.
- **SSE stage events as JSON dicts (not objects)**: Serializing StageEvent as `dict` in pipeline_runner.py avoids circular import with server.py — important for any Streamlit + FastAPI dual-process architecture.

### Key Lessons

1. **Facade contracts need enforcement, not just establishment.** Defining manager.py in Phase 2 was correct. Not auditing downstream adoption in Phases 7/9/11 was the gap. Add a pre-implementation checklist item: "Does this phase touch a module with a facade contract?"
2. **Build only what callers will use in v1.** fetch_all() was built speculatively (caching + parallelism). Neither pipeline_runner.py nor Analyzer used it. Defer parallelism optimizations to when a real caller needs them.
3. **Track which imports are wired end-to-end.** compute_diff was imported but never called — a one-line integration that would have closed a UX gap. Import ≠ integration. Test the full user flow, not just the unit.
4. **Wave 0 stubs are the most important phase artifact.** They define the contract before implementation. When stubs are thorough (covering all states, edge cases, and error paths), implementation is straightforward. When stubs are thin, implementation drifts.

### Cost Observations

- Model mix: ~80% sonnet, ~20% opus (opus used for planning/architecture, sonnet for execution)
- Sessions: ~15-20 sessions across 5 days
- Notable: Wave-based parallelization (executing independent plans in parallel) significantly reduced total wall-clock time per phase

---

## Cross-Milestone Trends

### Process Evolution

| Milestone | Timeline | Phases | Key Change |
|-----------|----------|--------|------------|
| v1.0 | 5 days | 11 | Baseline — first milestone with GSD workflow |

### Cumulative Quality

| Milestone | LOC | Gap Phases | Known Tech Debt Items |
|-----------|-----|------------|----------------------|
| v1.0 | 5,235 Python | 3 (Phases 9, 10, 11) | 6 items |

### Top Lessons (Verified Across Milestones)

1. Audit before closing — gap-closure phases are cheaper than post-ship fixes
2. Facade contracts established early must be audited for downstream adoption
