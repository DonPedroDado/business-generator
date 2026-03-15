# Phase 6: Report Generation + Citation Grounding - Research

**Researched:** 2026-03-15
**Domain:** LLM report generation, citation grounding, Plotly chart generation, Markdown serialization
**Confidence:** HIGH

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions

**Prompt structure:**
- Numbered chunk list — each retrieved chunk presented as `[N] [Market Signal] text...` or `[N] [Internal Doc] text...`. Sequential numbers (1-based), collection-type label in the header, chunk text inline.
- Collection labels in chunk headers — `[Market Signal]` for `source_collection == "market_data"`, `[Internal Doc]` for `source_collection == "internal_docs"`.
- Inline [N] citation style — LLM writes citations as `[1]` inline in the narrative.
- Dedicated contradiction instruction — prompt explicitly instructs: "If market signal data conflicts with internal company documents, explicitly note the contradiction and cite both sources."

**Citation verifier:**
- Retry-first policy — on phantom citation, re-submit the LLM call with appended instruction: "You cited [N] but only sources [1]–[M] exist. Revise to cite only valid sources." Max 2 retries.
- Hard-reject after retries — after 2 failed retries, raise `ReportError`.
- Valid citation = index in range — `[N]` is valid if `1 <= N <= len(retrieved_chunks)`. Positional mapping. No fuzzy text matching.

**Narrative structure:**
- 5 structured sections: Executive Summary, Market Signals, Internal Context, Contradictions & Tensions, Recommendations
- Warnings in top-level metadata field — `FusedResult.warnings` passed through to `AnalysisResult.warnings: list[str]`

**Chart scope and data format:**
- All 4 signal types trigger charts when sufficient data exists: stock prices (line), sentiment over time (bar/line), Google Trends (line), SEC filing volume (bar)
- Skip silently if < 2 data points — no ChartSpec generated, no warning
- `ChartSpec.data` is a Plotly-ready dict — output of `fig.to_dict()`. Phase 7 calls `go.Figure(chart_spec.data)`.

### Claude's Discretion
- Exact regex pattern for extracting `[N]` references from LLM output
- Section delimiter format in the LLM prompt (e.g., `## Executive Summary` headers, XML tags, or JSON schema)
- Whether LLM is prompted to output JSON (structured) or Markdown with headers (parsed)
- Sentiment score extraction from Reddit/news chunk metadata (field name, normalization)
- Whether `ReportError` is a subclass of a common project exception base or standalone
- Default `max_tokens` for the report LLM call (report generation needs more tokens than identity generation)

### Deferred Ideas (OUT OF SCOPE)
None — discussion stayed within phase scope.
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|-----------------|
| REPORT-01 | User can type a strategic question in natural language and receive a complete analysis report | LiteLLM call via `_build_litellm_kwargs`, `inject_identity()`, `query_fused()` — all established patterns; report module wires them together |
| REPORT-02 | Report includes narrative analysis with every claim linked to its source document or market signal | Inline `[N]` citation style + `SourceRef` list in `AnalysisResult.sources`; citation verifier ensures completeness |
| REPORT-03 | Report includes charts and visual representations of market signal data | Plotly 5.x `fig.to_dict()` pattern; chart extractor reads `FusedChunk.metadata` fields documented below |
| REPORT-04 | Source attribution is present on every claim — uncited outputs are not acceptable | Citation grounding verifier with 2-retry hard-reject; `ReportError` on persistent failure |
</phase_requirements>

---

## Summary

Phase 6 builds a pure-function report generation layer that sits between retrieval (Phase 5) and the dashboard (Phase 7). The entry point receives a `FusedResult` from `query_fused()` and a question string, then: (1) builds a numbered chunk prompt, (2) calls LiteLLM via the existing `_build_litellm_kwargs()`, (3) verifies every `[N]` citation is in range, and (4) extracts Plotly charts from chunk metadata. The result is a fully populated `AnalysisResult` with narrative, `SourceRef` list, `ChartSpec` list, and a `warnings` passthrough from `FusedResult`.

The codebase has strong prior art for every component. `inject_identity()`, `_build_litellm_kwargs()`, `FusedChunk`, and the `AnalysisResult` / `SourceRef` / `ChartSpec` dataclasses are all already defined. The main new work is: the prompt builder, the 5-section parser, the citation verifier loop, the chart extractor, and the Markdown serializer. All of these are pure functions following the project's established pattern.

One structural change is required in `analyzer.py` before Phase 6 implementation: `AnalysisResult` must gain a `warnings: list[str]` field to carry `FusedResult.warnings` through to Phase 7.

**Primary recommendation:** Implement as a new `src/business_generator/report/` subpackage with pure-function modules: `builder.py` (prompt + LLM call + parser), `verifier.py` (citation check + retry), `charts.py` (Plotly extraction), `export.py` (Markdown serialization), and `manager.py` (thin facade).

---

## Standard Stack

### Core
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| litellm | already in project | LLM calls for report generation | Established pattern via `_build_litellm_kwargs()` |
| plotly | 5.x (add to pyproject.toml) | Chart generation via `go.Figure`, `fig.to_dict()` | Locked decision in CONTEXT.md — Phase 7 renders with `go.Figure(chart_spec.data)` |
| pydantic | already in project | AnalysisResult validation (if switching to structured output) | Already used for CompanyIdentity |

### Supporting
| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| re (stdlib) | stdlib | Regex extraction of `[N]` citations | Pure stdlib; no additional dependency needed |
| json (stdlib) | stdlib | Parse LLM JSON output (if structured output mode) | Already used in identity generator |
| dataclasses (stdlib) | stdlib | AnalysisResult, SourceRef, ChartSpec already defined | No change needed |

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| Plotly `fig.to_dict()` | Matplotlib, Altair | Plotly is locked decision; Phase 7 expects `go.Figure(data)` |
| regex `[N]` extraction | LLM JSON output with structured citations | JSON output avoids regex brittleness but requires `response_format={"type": "json_object"}` support on all providers; Ollama support is partial |
| Markdown section parsing | XML tags in prompt | Markdown headers (`## Section Name`) are more LLM-native; XML tags are more parse-reliable but add prompt complexity |

**Installation:**
```bash
# Add to pyproject.toml dependencies:
# "plotly>=5.0"
pip install plotly
```

---

## Architecture Patterns

### Recommended Project Structure
```
src/business_generator/report/
├── __init__.py          # exports: generate_report, ReportError
├── builder.py           # build_prompt(), call_llm_for_report(), parse_sections()
├── verifier.py          # verify_citations(), retry_with_stricter_prompt()
├── charts.py            # extract_charts() — pure function, returns list[ChartSpec]
└── export.py            # to_markdown() — serializes AnalysisResult to .md string
```

The thin facade is `report/manager.py` or the `Analyzer.analyze()` body in Phase 8. For Phase 6, the public entry point is a standalone function `generate_report(fused_result, question, config) -> AnalysisResult` that Phase 8 wires into `Analyzer.analyze()`.

### Pattern 1: Prompt Builder
**What:** Numbered chunk list prepended after the identity pin, followed by the question.
**When to use:** Every LLM report call.

```python
# Construct messages for litellm.completion
def build_report_messages(
    chunks: list[FusedChunk],
    question: str,
    identity: CompanyIdentity | None = None,
) -> list[dict]:
    # Label mapping (locked decision)
    label_map = {
        "market_data": "[Market Signal]",
        "internal_docs": "[Internal Doc]",
    }
    numbered_chunks = ""
    for i, chunk in enumerate(chunks, start=1):
        label = label_map.get(chunk.source_collection, "[Unknown]")
        numbered_chunks += f"[{i}] {label} {chunk.text}\n\n"

    system_content = (
        "You are a strategic analyst. Answer the question using ONLY the numbered sources below.\n"
        "Cite every claim inline as [N]. "
        "If market signal data conflicts with internal company documents, "
        "explicitly note the contradiction and cite both sources.\n\n"
        "Structure your response with exactly these sections:\n"
        "## Executive Summary\n## Market Signals\n## Internal Context\n"
        "## Contradictions & Tensions\n## Recommendations\n\n"
        f"Sources:\n{numbered_chunks}"
    )
    messages = [{"role": "system", "content": system_content},
                {"role": "user", "content": question}]
    # Identity injection (IDENTITY-03)
    return inject_identity(messages, identity=identity)
```

### Pattern 2: Citation Verifier with Retry
**What:** Regex scan of LLM output for `[N]` patterns; retry with stricter prompt on out-of-range.
**When to use:** After every LLM report call before accepting the response.

```python
import re

def extract_citation_indices(text: str) -> set[int]:
    """Return set of all [N] values found in text (1-based)."""
    return {int(m) for m in re.findall(r'\[(\d+)\]', text)}

def verify_citations(narrative: str, chunk_count: int) -> list[int]:
    """Return list of phantom citation indices (out of range). Empty = valid."""
    found = extract_citation_indices(narrative)
    return [n for n in found if not (1 <= n <= chunk_count)]

# Retry loop (max 2 retries, then raise ReportError)
def call_with_citation_retry(messages, config, chunk_count, max_retries=2):
    for attempt in range(max_retries + 1):
        response = litellm.completion(**_build_litellm_kwargs(config, messages))
        narrative = response.choices[0].message.content
        phantoms = verify_citations(narrative, chunk_count)
        if not phantoms:
            return narrative
        if attempt < max_retries:
            retry_instruction = (
                f"You cited {phantoms} but only sources [1]–[{chunk_count}] exist. "
                "Revise to cite only valid sources."
            )
            messages = messages + [
                {"role": "assistant", "content": narrative},
                {"role": "user", "content": retry_instruction},
            ]
    raise ReportError(f"Phantom citations after {max_retries} retries: {phantoms}")
```

### Pattern 3: Section Parser
**What:** Split LLM Markdown output on `## ` headers into the 5 named sections.
**When to use:** After citation verification passes.

```python
SECTION_NAMES = [
    "Executive Summary",
    "Market Signals",
    "Internal Context",
    "Contradictions & Tensions",
    "Recommendations",
]

def parse_sections(narrative: str) -> dict[str, str]:
    """Split narrative on ## headers. Returns dict with SECTION_NAMES keys.
    Missing sections default to empty string."""
    sections: dict[str, str] = {name: "" for name in SECTION_NAMES}
    current = None
    for line in narrative.splitlines():
        if line.startswith("## "):
            header = line[3:].strip()
            if header in sections:
                current = header
                continue
        if current:
            sections[current] += line + "\n"
    return {k: v.strip() for k, v in sections.items()}
```

### Pattern 4: Chart Extractor (Pure Function)
**What:** Walk `FusedChunk.metadata` to extract time-series data; build Plotly figures; return `ChartSpec` list.
**When to use:** After sections are parsed, before building the final `AnalysisResult`.

The key insight: each fetcher stores different metadata fields (documented below). The chart extractor must be defensive — skip gracefully when fields are absent or < 2 data points.

```python
import plotly.graph_objects as go

def extract_charts(chunks: list[FusedChunk]) -> list[ChartSpec]:
    """Extract Plotly charts from chunk metadata. Returns list[ChartSpec].
    Skips silently if < 2 data points per signal type."""
    charts = []
    charts += _build_stock_charts(chunks)
    charts += _build_sentiment_charts(chunks)
    charts += _build_trends_charts(chunks)
    charts += _build_edgar_charts(chunks)
    return charts
```

### Pattern 5: SourceRef Construction
**What:** Build `SourceRef` for every chunk cited in the narrative.
**When to use:** After citation verification to populate `AnalysisResult.sources`.

```python
def build_source_refs(
    cited_indices: set[int],
    chunks: list[FusedChunk],
) -> list[SourceRef]:
    refs = []
    for idx in sorted(cited_indices):
        chunk = chunks[idx - 1]  # 1-based → 0-based
        label = chunk.metadata.get("source_url") or chunk.metadata.get("source", chunk.doc_id)
        refs.append(SourceRef(
            doc_id=chunk.doc_id,
            excerpt=chunk.text[:200],
            source_label=label,
        ))
    return refs
```

### Anti-Patterns to Avoid
- **Storing chart data as raw Python objects in `ChartSpec.data`:** Must be `fig.to_dict()` output — plain dict, JSON-serializable. Phase 7 calls `go.Figure(chart_spec.data)` directly.
- **Silently accepting uncited narrative:** Any `[N]` where N is out of range is a phantom citation. Never pass these to the caller.
- **Mutating the caller's messages list:** `inject_identity()` already returns `[identity_msg] + messages` (new list); the retry logic must also always create new lists.
- **Calling `_build_litellm_kwargs()` with identity-task `max_tokens=500`:** Report generation requires significantly more tokens. The CONTEXT.md flags `max_tokens` as Claude's discretion — use a higher default (e.g., 4000).
- **Parsing stock OHLCV data from chunk text (CSV string):** The `doc` field for StockFetcher is a CSV string. The chart extractor must parse this CSV string (via `io.StringIO` + `pandas.read_csv`) — not use metadata fields, which only contain `ticker`, `source`, `period`.

---

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Chart serialization | Custom dict formatter | `plotly.graph_objects.Figure.to_dict()` | Plotly's internal format handles axis types, layout, trace config; hand-rolled dicts break on edge cases |
| LLM call construction | New kwargs builder | `_build_litellm_kwargs()` already in `config_loader.py` | Handles all 4 providers, timeout mapping, base_url; no new plumbing needed |
| Identity injection | Repeat prompt prefix logic | `inject_identity()` from `identity/injector.py` | Already raises `RuntimeError` on missing identity; IDENTITY-03 compliance baked in |
| Section splitting | Complex NLP parsing | Simple `## ` header split | LLM reliably produces `## Section Name` headers when instructed; regex/NLP overkill |

**Key insight:** The project has already built all the LLM plumbing in Phases 2–3. Phase 6 is orchestration of existing pieces, not new infrastructure.

---

## Common Pitfalls

### Pitfall 1: Stock Chart Data Is in the Doc String, Not Metadata
**What goes wrong:** `FusedChunk.metadata` for yfinance chunks has only `{"source": "yfinance", "ticker": "AAPL", "source_url": "", "period": "1y"}`. The OHLCV time-series is in `FusedChunk.text` as a CSV string (format: `"AAPL price history (1y):\nDate,Open,High,Low,Close,..."`).
**Why it happens:** `StockFetcher._fetch_ticker_sync()` builds the CSV via `hist.reset_index().to_csv(index=False)` and stores it as the document text.
**How to avoid:** Parse `chunk.text` with `pandas.read_csv(io.StringIO(csv_part))` after stripping the header line. Check `chunk.metadata.get("source") == "yfinance"` to identify stock chunks.
**Warning signs:** Chart extractor returns 0 charts for stock data even when yfinance chunks are present.

### Pitfall 2: Reddit Metadata Has No Sentiment Score Field
**What goes wrong:** `RedditFetcher` stores `{"source": "reddit", "score": int, ...}` where `score` is the Reddit upvote count, NOT a sentiment score. There is no `sentiment_score` field in any fetcher's metadata.
**Why it happens:** Sentiment scores were never computed in Phase 4 — PRAW returns raw post text and upvotes.
**How to avoid:** For "sentiment over time" charts, the chart extractor must derive a proxy signal. Options (Claude's discretion): (a) use `metadata["score"]` (upvotes) as a proxy for positive sentiment on that date; (b) skip sentiment charts entirely if no `sentiment_score` field; (c) derive a simple heuristic from chunk text. The safest approach: check for `metadata.get("sentiment_score")` first, fall back to `metadata.get("score", 0)` as a proxy, document this in code comments.
**Warning signs:** REPORT-03 requirement for sentiment charts cannot be fulfilled from metadata alone without a sentiment derivation step.

### Pitfall 3: AnalysisResult.warnings Field Does Not Exist Yet
**What goes wrong:** `AnalysisResult` in `analyzer.py` only has `narrative`, `sources`, `charts_data`. The CONTEXT.md mandates `warnings: list[str]` as a passthrough for `FusedResult.warnings`. The existing contract test (`test_analysis_result_fields`) only checks those 3 fields.
**Why it happens:** `analyzer.py` was written as a Phase 3 stub before the warnings pattern was established in Phase 5.
**How to avoid:** Plan 06-01 (Pydantic result object / schema) must add `warnings: list[str] = field(default_factory=list)` to `AnalysisResult`. The existing contract test at `tests/test_analyzer_contract.py::test_analysis_result_fields` must be updated to include the new field.
**Warning signs:** `AttributeError: 'AnalysisResult' object has no attribute 'warnings'` at runtime.

### Pitfall 4: Trends Metadata Has No Numeric Time-Series
**What goes wrong:** `TrendsFetcher` stores `{"source": "trends", "trend": str, "traffic": "2M+"}`. Traffic is a string like "2M+" — not a numeric time-series value suitable for a line chart.
**Why it happens:** `trendspyg.download_google_trends_rss` returns current trending topics with string traffic estimates, not historical query-specific interest data.
**How to avoid:** For Google Trends charts, use the `published` field (stored as string in `chunk.metadata` via `pub_str`) as the x-axis, and attempt to parse `traffic` as a numeric value (strip "M+", "K+" suffixes). If parsing fails or < 2 data points exist, skip silently per the locked decision.
**Warning signs:** All Google Trends charts silently skipped because traffic strings cannot be parsed.

### Pitfall 5: EDGAR Metadata Has No Filing Date
**What goes wrong:** `EdgarFetcher` stores `{"source": "edgar", "ticker": str, "form": str, "source_url": "", "company": str}`. There is no `period` or `date` field in EDGAR metadata for bar chart x-axis.
**Why it happens:** The filing period was not extracted in Phase 4.
**How to avoid:** For "SEC filing volume" bar charts, group by `metadata["form"]` (e.g., bar chart of {"10-K": count, "10-Q": count}) instead of time-based x-axis. This is a valid visualization of filing presence. The CONTEXT.md specifies "period × filing count" — with only form type available, the x-axis should be form type rather than calendar period.
**Warning signs:** Bar chart x-axis labels show form types ("10-K", "10-Q") not calendar periods — this is acceptable and should be documented.

### Pitfall 6: LLM max_tokens Too Low for Report Output
**What goes wrong:** The identity generator uses `max_tokens=500`. Reusing this for report generation truncates the 5-section narrative mid-sentence.
**Why it happens:** `_call_llm` in `identity/generator.py` hardcodes `max_tokens=500` for its specific task. `Analyzer._config["max_tokens"]` defaults to 2000 (locked in Phase 3).
**How to avoid:** Use `Analyzer._config["max_tokens"]` (default 2000) when building LiteLLM kwargs. The CONTEXT.md flags `max_tokens` for report calls as Claude's discretion — 4000 is a reasonable default for 5 narrative sections with citations.

### Pitfall 7: `plotly` Not in pyproject.toml
**What goes wrong:** `import plotly.graph_objects as go` fails at runtime with `ModuleNotFoundError`.
**Why it happens:** `plotly` is not listed in `pyproject.toml` dependencies (confirmed by inspection).
**How to avoid:** Plan 06-04 must add `"plotly>=5.0"` to `pyproject.toml` dependencies.

---

## Code Examples

Verified patterns from existing source code:

### LiteLLM Call via _build_litellm_kwargs (from config_loader.py)
```python
# Source: src/business_generator/config_loader.py
import litellm
from business_generator.config_loader import _build_litellm_kwargs

response = litellm.completion(**_build_litellm_kwargs(config, messages))
narrative = response.choices[0].message.content
```

### inject_identity Usage (from identity/injector.py)
```python
# Source: src/business_generator/identity/injector.py
# inject_identity always returns NEW list — never mutates caller's list
messages = inject_identity(messages, identity=identity)
# Raises RuntimeError if no approved identity exists
```

### FusedChunk Fields Available for Chart Extraction (from retrieval/score_fusion.py)
```python
# Source: src/business_generator/retrieval/score_fusion.py
@dataclass
class FusedChunk:
    text: str                  # document text (stock: CSV string; others: prose)
    fused_score: float
    source_collection: str     # "internal_docs" or "market_data"
    doc_id: str
    metadata: dict             # never None values; fetcher-specific fields below
```

**Metadata fields by source (verified from fetcher implementations):**
```python
# yfinance chunks: metadata["source"] == "yfinance"
{"source": "yfinance", "ticker": "AAPL", "source_url": "", "period": "1y"}
# OHLCV data is in chunk.text as CSV string

# Reddit chunks: metadata["source"] == "reddit"
{"source": "reddit", "source_url": "https://...", "title": "...", "score": 10, "subreddits": "..."}
# No sentiment_score field — score is upvote count

# NewsAPI chunks: metadata["source"] == "newsapi"
{"source": "newsapi", "source_url": "...", "title": "...", "published_at": "2026-03-15T00:00:00Z"}
# No sentiment_score field

# Google Trends chunks: metadata["source"] == "trends"
{"source": "trends", "source_url": "...", "query": "...", "trend": "AI tools", "traffic": "2M+"}
# published stored in chunk.text, not metadata

# EDGAR chunks: metadata["source"] == "edgar"
{"source": "edgar", "ticker": "AAPL", "form": "10-K", "source_url": "", "company": "Apple Inc."}
# No filing date field
```

### Plotly fig.to_dict() Pattern (ChartSpec.data format)
```python
# Source: Context7 — plotly/plotly.py
import plotly.graph_objects as go

fig = go.Figure(
    data=[go.Scatter(x=dates, y=prices, mode='lines', name='Close Price')],
    layout=go.Layout(title=f"{ticker} Price History", xaxis_title="Date", yaxis_title="Price (USD)")
)
# ChartSpec.data = fig.to_dict()
chart_spec = ChartSpec(
    chart_type="line",
    title=f"{ticker} Price History",
    data=fig.to_dict(),  # Phase 7 calls go.Figure(chart_spec.data) to reconstruct
)
```

### AnalysisResult with warnings field (required addition to analyzer.py)
```python
# Existing (Phase 3 stub):
@dataclass
class AnalysisResult:
    narrative: str
    sources: list[SourceRef] = field(default_factory=list)
    charts_data: list[ChartSpec] = field(default_factory=list)

# Required addition for Phase 6 (Plan 06-01):
@dataclass
class AnalysisResult:
    narrative: str
    sources: list[SourceRef] = field(default_factory=list)
    charts_data: list[ChartSpec] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)  # passthrough from FusedResult.warnings
```

### Markdown Export Pattern
```python
# Pattern consistent with project's string-building style
def to_markdown(result: AnalysisResult, chunks: list[FusedChunk]) -> str:
    lines = []
    lines.append("# Analysis Report\n")
    # Narrative is already structured with ## headers from the 5-section parser
    lines.append(result.narrative)
    lines.append("\n---\n## Sources\n")
    for i, ref in enumerate(result.sources, start=1):
        lines.append(f"[{i}] **{ref.source_label}** — {ref.excerpt[:100]}...")
    if result.charts_data:
        lines.append("\n---\n## Charts\n")
        for chart in result.charts_data:
            lines.append(f"**{chart.title}** ({chart.chart_type} chart)")
    if result.warnings:
        lines.append("\n---\n## Warnings\n")
        for w in result.warnings:
            lines.append(f"> {w}")
    return "\n".join(lines)
```

---

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| Manual citation linking (user copies sources) | Programmatic citation grounding with rejection path | Phase 6 design decision | Uncited outputs are structurally impossible |
| Flat LLM narrative | Structured 5-section report with contradictions section | Phase 6 design decision | Blend ratio's analytical value surfaces explicitly |
| Chart data as provider-specific objects | `fig.to_dict()` — provider-agnostic dict | Plotly 4.x introduced `.to_dict()` | Phase 7 renders with `go.Figure(data)` with no re-processing |

**Deprecated/outdated:**
- `plotly.offline.iplot()`: In-notebook rendering approach, not relevant here. Use `fig.to_dict()` + render in Phase 7.
- `plotly.express` for complex multi-trace charts: Fine for simple use, but `go.Figure` gives explicit control over trace types required for mixed chart types.

---

## Open Questions

1. **Sentiment chart data source**
   - What we know: No fetcher stores a `sentiment_score` field. Reddit `score` = upvotes. NewsAPI `published_at` exists.
   - What's unclear: Whether to build a per-date aggregated upvote chart, skip sentiment charts entirely, or add a simple keyword-based sentiment heuristic.
   - Recommendation: Claude's discretion — use Reddit `score` (upvotes) aggregated by date as a proxy for sentiment signal. Document the proxy in code comments. If < 2 Reddit chunks with date metadata, skip the chart silently.

2. **EDGAR filing period chart x-axis**
   - What we know: No `period` or `date` in EDGAR metadata — only `form` type.
   - What's unclear: Whether the CONTEXT.md intent was a true time-series (requires date extraction from filing text) or a simpler form-type distribution.
   - Recommendation: Use form type as x-axis (count of 10-K vs 10-Q chunks). Name the chart "SEC Filing Distribution" rather than "Filing Volume over Time" to accurately describe what's being shown.

3. **Prompt output format: Markdown vs JSON**
   - What we know: Identity generator uses `response_format={"type": "json_object"}` successfully. LiteLLM passes this to OpenAI/Anthropic. Ollama support for `response_format` is model-dependent.
   - What's unclear: Whether `response_format={"type": "json_object"}` works reliably for report-length output across all 4 providers.
   - Recommendation (Claude's discretion): Use Markdown with `## ` headers. It's more robust across providers and avoids JSON escaping issues for long narrative text. The 5-section parser is straightforward.

---

## Validation Architecture

### Test Framework
| Property | Value |
|----------|-------|
| Framework | pytest (from pyproject.toml `[project.optional-dependencies].dev`) |
| Config file | `pyproject.toml` — `[tool.pytest.ini_options]` |
| Quick run command | `pytest tests/test_report.py -x -q` |
| Full suite command | `pytest tests/ -q` |

### Phase Requirements → Test Map
| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| REPORT-01 | `generate_report(fused_result, question, config)` returns `AnalysisResult` with non-empty narrative | unit | `pytest tests/test_report.py::test_generate_report_returns_analysis_result -x` | ❌ Wave 0 |
| REPORT-01 | LLM call uses `_build_litellm_kwargs` and `inject_identity` | unit | `pytest tests/test_report.py::test_prompt_builder_includes_identity_and_chunks -x` | ❌ Wave 0 |
| REPORT-02 | All `[N]` citations in narrative are in range 1..len(chunks) | unit | `pytest tests/test_report.py::test_citation_verifier_accepts_valid_citations -x` | ❌ Wave 0 |
| REPORT-02 | `AnalysisResult.sources` contains SourceRef for each cited chunk index | unit | `pytest tests/test_report.py::test_source_refs_built_from_cited_indices -x` | ❌ Wave 0 |
| REPORT-04 | Phantom citation triggers retry | unit | `pytest tests/test_report.py::test_verifier_retries_on_phantom_citation -x` | ❌ Wave 0 |
| REPORT-04 | After 2 retries with phantoms, `ReportError` is raised | unit | `pytest tests/test_report.py::test_verifier_raises_after_max_retries -x` | ❌ Wave 0 |
| REPORT-03 | Stock chunk with ≥2 data points produces `ChartSpec` with `chart_type="line"` | unit | `pytest tests/test_report.py::test_chart_extractor_stock_line_chart -x` | ❌ Wave 0 |
| REPORT-03 | `ChartSpec.data` is `fig.to_dict()` — `go.Figure(chart_spec.data)` reconstructs without error | unit | `pytest tests/test_report.py::test_chart_spec_data_is_plotly_figure_dict -x` | ❌ Wave 0 |
| REPORT-03 | Skip chart silently when < 2 data points | unit | `pytest tests/test_report.py::test_chart_extractor_skips_insufficient_data -x` | ❌ Wave 0 |
| REPORT-01 | `to_markdown()` returns string with ## section headers and source list | unit | `pytest tests/test_report.py::test_markdown_export_structure -x` | ❌ Wave 0 |
| REPORT-01 | `AnalysisResult.warnings` carries `FusedResult.warnings` through | unit | `pytest tests/test_report.py::test_warnings_passthrough -x` | ❌ Wave 0 |

### Sampling Rate
- **Per task commit:** `pytest tests/test_report.py -x -q`
- **Per wave merge:** `pytest tests/ -q`
- **Phase gate:** Full suite green before `/gsd:verify-work`

### Wave 0 Gaps
- [ ] `tests/test_report.py` — covers all REPORT-XX tests above (does not exist yet)
- [ ] `src/business_generator/report/__init__.py` — package init
- [ ] `src/business_generator/report/builder.py` — prompt builder and section parser
- [ ] `src/business_generator/report/verifier.py` — citation verifier with retry
- [ ] `src/business_generator/report/charts.py` — Plotly chart extractor
- [ ] `src/business_generator/report/export.py` — Markdown serializer
- [ ] `pyproject.toml` — add `"plotly>=5.0"` to dependencies
- [ ] `src/business_generator/analyzer.py` — add `warnings: list[str]` field to `AnalysisResult`
- [ ] `tests/test_analyzer_contract.py` — update `test_analysis_result_fields` to assert `warnings` field exists

---

## Sources

### Primary (HIGH confidence)
- Codebase inspection — `src/business_generator/analyzer.py`, `config_loader.py`, `identity/injector.py`, `retrieval/score_fusion.py`, `retrieval/query.py` — data contracts, available fields, established patterns
- Codebase inspection — `src/business_generator/fetchers/stock.py`, `reddit.py`, `trends.py`, `edgar.py` — exact metadata field names stored per fetcher
- `pyproject.toml` — confirmed `plotly` is absent from dependencies; pytest config verified

### Secondary (MEDIUM confidence)
- Plotly 5.x `fig.to_dict()` API — standard and stable since Plotly 4.0; `go.Figure(dict)` reconstruction is the documented round-trip pattern

### Tertiary (LOW confidence)
- Reddit `score` as sentiment proxy — single-source rationale; not validated against a sentiment benchmark

---

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH — all libraries except plotly already in project; plotly is locked decision
- Architecture: HIGH — all integration points verified from actual source code
- Pitfalls: HIGH for stock/reddit/edgar metadata gaps (code-verified); MEDIUM for sentiment derivation approach
- Chart data format: HIGH — `fig.to_dict()` is stable Plotly API

**Research date:** 2026-03-15
**Valid until:** 2026-04-15 (stable dependencies; LiteLLM provider compatibility could shift faster)
