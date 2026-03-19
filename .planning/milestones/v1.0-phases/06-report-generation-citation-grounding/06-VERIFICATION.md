---
phase: 06-report-generation-citation-grounding
verified: 2026-03-15T21:00:00Z
status: passed
score: 18/18 must-haves verified
re_verification: false
gaps: []
human_verification: []
---

# Phase 6: Report Generation & Citation Grounding — Verification Report

**Phase Goal:** Build a report generation pipeline that takes AnalysisResult chunks, calls the LLM with a grounded prompt, verifies all citations are in-range, extracts charts, and serializes to Markdown.
**Verified:** 2026-03-15T21:00:00Z
**Status:** PASSED
**Re-verification:** No — initial verification

---

## Goal Achievement

### Observable Truths

| #  | Truth                                                                                 | Status     | Evidence                                                                                  |
|----|---------------------------------------------------------------------------------------|------------|-------------------------------------------------------------------------------------------|
| 1  | AnalysisResult has a warnings field (list[str]) that carries FusedResult.warnings    | VERIFIED   | `analyzer.py` line 60: `warnings: list[str] = field(default_factory=list)`; contract test passes |
| 2  | build_report_messages() builds numbered chunk list with [Market Signal]/[Internal Doc] labels and identity pin | VERIFIED | `builder.py` lines 73-86; 8 passing tests in test_llm_prompt.py |
| 3  | parse_sections() splits LLM Markdown output into 5 named section dict                | VERIFIED   | `builder.py` lines 89-114; tests pass including missing-section returns empty string      |
| 4  | build_source_refs() maps 1-based cited indices to SourceRef objects from chunks       | VERIFIED   | `builder.py` lines 117-141; 6 passing tests covering URL preference, fallback, truncation |
| 5  | verify_citations() returns [] for valid citations, phantom indices for out-of-range  | VERIFIED   | `verifier.py` lines 28-40; 6 passing tests covering boundary cases, zero index, multi-phantom |
| 6  | call_with_citation_retry raises ReportError after 2 retries when phantoms persist    | VERIFIED   | `verifier.py` lines 43-92; tests confirm exactly 3 LLM calls, no original list mutation  |
| 7  | On phantom citation, retry appends corrective instruction — original list not mutated | VERIFIED  | `verifier.py` line 87: `current_messages = current_messages + [...]`; mutation test passes |
| 8  | extract_charts() returns ChartSpec list from FusedChunk metadata for all 4 sources   | VERIFIED   | `charts.py` lines 188-207 — aggregates _build_stock_charts, _build_sentiment_charts, _build_trends_charts, _build_edgar_charts |
| 9  | Stock chunks with >=2 OHLCV rows produce ChartSpec chart_type="line"; fig.to_dict()  | VERIFIED   | `charts.py` lines 24-72; smoke test confirms go.Figure(chart_spec.data) reconstructs     |
| 10 | Any signal type with < 2 data points produces no ChartSpec — silently skipped        | VERIFIED   | All 4 builders implement `if len(...) < 2: return []`; 4 skip tests pass                 |
| 11 | plotly>=5.0 is in pyproject.toml dependencies                                         | VERIFIED   | `pyproject.toml` line 28: `"plotly>=5.0"`                                                |
| 12 | generate_report(fused_result, question, config) returns AnalysisResult with non-empty narrative | VERIFIED | `__init__.py` lines 17-75; 4 passing tests in test_report_schema.py          |
| 13 | AnalysisResult.warnings carries FusedResult.warnings through unchanged                | VERIFIED   | `__init__.py` line 74: `warnings=list(fused_result.warnings)`; test_warnings_passthrough passes |
| 14 | AnalysisResult.sources contains SourceRef for every [N] cited in the narrative        | VERIFIED   | `__init__.py` lines 63-65; test_generate_report_sources_from_cited_indices passes         |
| 15 | AnalysisResult.charts_data contains ChartSpec list from extract_charts()              | VERIFIED   | `__init__.py` line 68: `charts = extract_charts(chunks)`; wired into AnalysisResult       |
| 16 | to_markdown(result) returns string with ## headers, source list, optional warnings    | VERIFIED   | `export.py` lines 11-48; 6 passing tests including empty-charts omission, warnings toggle|
| 17 | All 5 Phase 6 test files green with zero skips                                        | VERIFIED   | pytest output: 50 tests in Phase 6 files, 0 skips, 0 failures                            |
| 18 | Full test suite remains green after Phase 6 additions                                 | VERIFIED   | `pytest tests/ -q`: 175 passed, 5 skipped (pre-existing), 1 xpassed, 0 failures          |

**Score:** 18/18 truths verified

---

### Required Artifacts

| Artifact                                         | Expected                                        | Status     | Details                                                  |
|--------------------------------------------------|-------------------------------------------------|------------|----------------------------------------------------------|
| `src/business_generator/analyzer.py`             | AnalysisResult with warnings field added        | VERIFIED   | `warnings: list[str] = field(default_factory=list)` at line 60 |
| `src/business_generator/report/__init__.py`      | Package init with ReportError + generate_report | VERIFIED   | Full generate_report() implementation; `__all__ = ["ReportError", "generate_report"]` |
| `src/business_generator/report/builder.py`       | build_report_messages, parse_sections, build_source_refs, SECTION_NAMES | VERIFIED | All 4 exports present and substantive |
| `src/business_generator/report/verifier.py`      | extract_citation_indices, verify_citations, call_with_citation_retry | VERIFIED | All 3 exports present; retry loop with ReportError raise |
| `src/business_generator/report/charts.py`        | extract_charts pure function                    | VERIFIED   | 4 private builders wired into extract_charts(); 11 passing tests |
| `src/business_generator/report/export.py`        | to_markdown serializer                          | VERIFIED   | Full implementation; 6 passing tests                     |
| `pyproject.toml`                                 | plotly>=5.0 dependency                          | VERIFIED   | Line 28: `"plotly>=5.0"`                                 |
| `tests/test_report_schema.py`                    | Real tests for REPORT-01/02 integration         | VERIFIED   | 4 passing tests; zero skips                              |
| `tests/test_llm_prompt.py`                       | Real tests for REPORT-02 prompt builder         | VERIFIED   | 13 passing tests; zero skips                             |
| `tests/test_citation_verifier.py`                | Real tests for REPORT-04 citation verifier      | VERIFIED   | 13 passing tests; zero skips                             |
| `tests/test_chart_generation.py`                 | Real tests for REPORT-03 chart extractor        | VERIFIED   | 11 passing tests; zero skips                             |
| `tests/test_markdown_export.py`                  | Real tests for REPORT-01 Markdown export        | VERIFIED   | 6 passing tests; zero skips (plus 3 extra beyond plan)   |

---

### Key Link Verification

| From                                               | To                                                     | Via                                       | Status   | Details                                                          |
|----------------------------------------------------|--------------------------------------------------------|-------------------------------------------|----------|------------------------------------------------------------------|
| `report/__init__.py::generate_report`              | `report/builder.py::build_report_messages`             | direct call line 56                       | WIRED    | `messages = build_report_messages(chunks, question)`             |
| `report/__init__.py::generate_report`              | `report/verifier.py::call_with_citation_retry`         | direct call line 57                       | WIRED    | `narrative = call_with_citation_retry(messages, report_config, len(chunks))` |
| `report/__init__.py::generate_report`              | `report/charts.py::extract_charts`                     | direct call line 68                       | WIRED    | `charts = extract_charts(chunks)`                                |
| `report/__init__.py::generate_report`              | `analyzer.py::AnalysisResult`                          | return statement lines 70-75              | WIRED    | `return AnalysisResult(narrative=..., sources=..., charts_data=..., warnings=...)` |
| `report/builder.py::build_report_messages`         | `identity/injector.py::inject_identity`                | line 86: `return inject_identity(messages)` | WIRED  | Imports and calls inject_identity; test mocks confirm it is invoked |
| `report/builder.py::build_report_messages`         | `retrieval/score_fusion.py::FusedChunk`                | chunk.source_collection label mapping     | WIRED    | `label = _COLLECTION_LABELS.get(chunk.source_collection, "[Unknown]")` |
| `report/verifier.py::call_with_citation_retry`     | `config_loader.py::_build_litellm_kwargs`              | line 75: `litellm.completion(**_build_litellm_kwargs(config, current_messages))` | WIRED | Import confirmed at top of verifier.py |
| `report/verifier.py::call_with_citation_retry`     | `report/__init__.py::ReportError`                      | line 92: `raise ReportError(...)`         | WIRED    | Import `from business_generator.report import ReportError`       |
| `report/charts.py::extract_charts`                 | `retrieval/score_fusion.py::FusedChunk`                | chunk.metadata dispatch                   | WIRED    | `c.metadata.get("source") == "yfinance"` etc. in all 4 builders  |
| `report/charts.py`                                 | `analyzer.py::ChartSpec`                               | `ChartSpec(chart_type=..., data=fig.to_dict())` | WIRED | Import at top; used in all 4 private builders                    |
| `tests/test_analyzer_contract.py`                  | `analyzer.py::AnalysisResult`                          | `assert isinstance(result.warnings, list)` | WIRED  | Line 28 in test file; test passes                                |

---

### Requirements Coverage

| Requirement | Source Plans          | Description                                                                | Status    | Evidence                                                              |
|-------------|-----------------------|----------------------------------------------------------------------------|-----------|-----------------------------------------------------------------------|
| REPORT-01   | 06-01, 06-02, 06-05   | User can type a strategic question and receive a complete analysis report  | SATISFIED | generate_report() returns AnalysisResult; to_markdown() serializes it |
| REPORT-02   | 06-01, 06-02, 06-03   | Report includes narrative with every claim linked to its source           | SATISFIED | build_source_refs maps [N] citations to SourceRef; call_with_citation_retry enforces citations |
| REPORT-03   | 06-01, 06-04          | Report includes charts and visual representations of market signal data    | SATISFIED | extract_charts() produces ChartSpec for stock, sentiment, trends, EDGAR |
| REPORT-04   | 06-01, 06-03          | Source attribution present on every claim — uncited outputs not acceptable | SATISFIED | verify_citations() detects phantoms; ReportError raised after 2 retries |

All 4 requirements mapped to Phase 6 in REQUIREMENTS.md are satisfied. No orphaned requirements.

---

### Anti-Patterns Found

| File | Pattern | Severity | Impact |
|------|---------|----------|--------|
| None | — | — | — |

No TODO/FIXME/placeholder comments found in any Phase 6 implementation files. No stub returns (`return null`, `return {}`, `return []` without logic). No `generate_report = None` placeholder remains — fully replaced with real implementation.

---

### Human Verification Required

None. All observable behaviors in Phase 6 are unit-testable (pure functions, mocked LLM calls). The dashboard rendering of ChartSpec objects is out of scope for Phase 6 and deferred to Phase 7 (DASH-05).

---

## Gaps Summary

No gaps. All 18 must-have truths verified against actual codebase. The report generation pipeline is complete end-to-end:

- `AnalysisResult.warnings` field exists and passes through FusedResult.warnings unchanged
- `builder.py` assembles LLM prompt with identity pin, numbered chunks, section structure, and SourceRef mapping
- `verifier.py` enforces citation grounding with regex extraction, range checking, retry loop, and ReportError on failure
- `charts.py` extracts Plotly figures from all 4 market signal source types; fig.to_dict() round-trip confirmed
- `export.py` serializes AnalysisResult to Markdown with optional Charts and Warnings sections
- `report/__init__.py` wires all submodules into a single `generate_report()` entry point
- Full test suite: 175 passed, 5 pre-existing skips, 0 failures; 50 Phase 6 tests with zero skips

---

_Verified: 2026-03-15T21:00:00Z_
_Verifier: Claude (gsd-verifier)_
