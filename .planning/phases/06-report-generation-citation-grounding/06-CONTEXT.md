# Phase 6: Report Generation + Citation Grounding - Context

**Gathered:** 2026-03-15
**Status:** Ready for planning

<domain>
## Phase Boundary

Build the report generation layer that sits between retrieval (Phase 5) and the dashboard (Phase 7). Receives `FusedResult.chunks` + approved company identity, calls the LLM via LiteLLM, and produces a citation-grounded `AnalysisResult` with structured narrative sections, verified source attributions, and Plotly chart specs. This phase does NOT build the web dashboard (Phase 7) or wire the full SDK pipeline (Phase 8).

</domain>

<decisions>
## Implementation Decisions

### Prompt structure
- **Numbered chunk list** — each retrieved chunk presented as `[N] [Market Signal] text...` or `[N] [Internal Doc] text...`. Sequential numbers (1-based), collection-type label in the header, chunk text inline. Simple, LLM-native, easy for the verifier to parse.
- **Collection labels in chunk headers** — `[Market Signal]` for `source_collection == "market_data"`, `[Internal Doc]` for `source_collection == "internal_docs"`. Enables the LLM to write "market signals indicate X [1] while our internal data shows Y [4]" without guessing source type.
- **Inline [N] citation style** — LLM writes citations as `[1]` inline in the narrative: "Enterprise SaaS spending is growing [1]." Clean to read, standard, trivially regex-parseable by the verifier.
- **Dedicated contradiction instruction** — Prompt explicitly instructs: "If market signal data conflicts with internal company documents, explicitly note the contradiction and cite both sources." This surfaces the core value of the blend ratio — not left to the LLM's discretion.

### Citation verifier
- **Retry-first policy** — On phantom citation (LLM cites [N] where N > len(chunks)), re-submit the LLM call with an appended instruction: "You cited [N] but only sources [1]–[M] exist. Revise to cite only valid sources." Max 2 retries.
- **Hard-reject after retries** — After 2 failed retries, raise `ReportError`. Consistent with the project rule: uncited outputs are not acceptable. Callers must handle this.
- **Valid citation = index in range** — `[N]` is valid if `1 <= N <= len(retrieved_chunks)`. Positional mapping — `[1]` always means `chunks[0]`. No fuzzy text matching. No excerpt comparison. Deterministic and cheap.

### Narrative structure
- **5 structured sections** — LLM output parsed into:
  1. Executive Summary
  2. Market Signals
  3. Internal Context
  4. Contradictions & Tensions
  5. Recommendations
  The "Contradictions & Tensions" section makes the blend ratio's value visible and gives it a dedicated home rather than burying it inline.
- **Warnings in top-level metadata field** — `FusedResult.warnings` (e.g., "market collection empty, alpha adjusted to 0.0") are passed through to `AnalysisResult.warnings: list[str]`. Phase 7 renders them as a banner above the report. Consistent with the project-wide pattern (`IngestResult.warnings`, `FusedResult.warnings`). Never mixed into narrative content.

### Chart scope and data format
- **All 4 signal types trigger charts** when sufficient data exists:
  - Stock prices → line chart (date × price), from yfinance OHLCV metadata
  - Sentiment over time → bar or line chart (date × sentiment score), from Reddit/news metadata
  - Google Trends → line chart (date × relative interest), from trendspyg metadata
  - SEC filing volume → bar chart (period × filing count), from EDGAR metadata
- **Skip silently if < 2 data points** — No ChartSpec generated, no warning emitted. Phase 7 renders whatever charts exist; the report is still valid with 0 charts.
- **ChartSpec.data is a Plotly-ready dict** — `ChartSpec.data` contains the output of `fig.to_dict()`. Phase 7 calls `go.Figure(chart_spec.data)` with no re-processing. Tight coupling to Plotly is acceptable — Plotly is already the declared dependency for REPORT-03.

### Claude's Discretion
- Exact regex pattern for extracting `[N]` references from LLM output
- Section delimiter format in the LLM prompt (e.g., `## Executive Summary` headers, XML tags, or JSON schema)
- Whether LLM is prompted to output JSON (structured) or Markdown with headers (parsed)
- Sentiment score extraction from Reddit/news chunk metadata (field name, normalization)
- Whether `ReportError` is a subclass of a common project exception base or standalone
- Default `max_tokens` for the report LLM call (report generation needs more tokens than identity generation)

</decisions>

<specifics>
## Specific Ideas

- The "Contradictions & Tensions" section name is intentional — it makes the blend ratio's analytical value explicit. Users who set 70% market / 30% internal should see a report that actively highlights where market reality diverges from internal assumptions.
- The retry-with-stricter-prompt approach mirrors how humans would coach the LLM: "you made a mistake, here's the constraint, try again." Two retries is enough; more would be slow.
- `ChartSpec.data = fig.to_dict()` means Phase 6 owns the chart design (colors, axis labels, title) — Phase 7 just renders. This keeps dashboard code thin.

</specifics>

<code_context>
## Existing Code Insights

### Reusable Assets
- `src/business_generator/analyzer.py` — `AnalysisResult`, `SourceRef`, `ChartSpec` dataclass contracts already defined and locked. `Analyzer.analyze()` is the entry point Phase 8 will call into Phase 6's report module.
- `src/business_generator/identity/generator.py` — `inject_identity()` returns `[identity_msg] + messages`. Phase 6's prompt builder calls this to prepend the identity pin before adding chunk context and the user question.
- `src/business_generator/config_loader.py` — `_build_litellm_kwargs()` constructs the LiteLLM call dict from config. Phase 6 uses the same function — no new LLM plumbing needed.
- `src/business_generator/retrieval/score_fusion.py` — `FusedChunk` fields available: `text`, `fused_score`, `source_collection`, `doc_id`, `metadata`. Phase 6 uses `text` for prompt, `source_collection` for chunk labels, `doc_id` for `SourceRef.doc_id`, `metadata` for chart data extraction.

### Established Patterns
- **Dataclass + warnings list**: `IngestResult.warnings`, `FusedResult.warnings` — `AnalysisResult.warnings` follows the same pattern
- **No silent failures**: every anomaly surfaces in result object or raises — `ReportError` after 2 retries honors this
- **Pure functions for computation**: `fuse_scores()`, chunker, keyword extractor — citation verifier and chart extractor should be pure functions, not class methods
- **Thin facade managers**: `identity/manager.py`, `ingestion/manager.py` — report module should be equally thin at the public surface

### Integration Points
- `identity/generator.py` → `inject_identity()` — Phase 6 calls this to build the messages list before the LLM call
- `retrieval/query.py` → `query_fused()` — Phase 8 calls this, then passes `FusedResult` to Phase 6's report generator
- `analyzer.py` → `Analyzer.analyze()` — Phase 8 wires Phase 6 into the stub body; Phase 6's public function signature must match what Phase 8 expects to call
- `config_loader.py` → `_build_litellm_kwargs()` — Phase 6 reuses this for the LLM call; no new config handling needed

</code_context>

<deferred>
## Deferred Ideas

None — discussion stayed within phase scope.

</deferred>

---

*Phase: 06-report-generation-citation-grounding*
*Context gathered: 2026-03-15*
