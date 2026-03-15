---
phase: 06-report-generation-citation-grounding
plan: "05"
subsystem: api
tags: [litellm, markdown, report, citation, AnalysisResult, FusedResult]

# Dependency graph
requires:
  - phase: 06-report-generation-citation-grounding
    provides: "builder.py (build_report_messages, parse_sections, build_source_refs), verifier.py (call_with_citation_retry, extract_citation_indices), charts.py (extract_charts)"
  - phase: 05-blend-ratio-score-fusion
    provides: "FusedResult dataclass with chunks and warnings"
  - phase: 03-llm-configuration-sdk-api-contract
    provides: "AnalysisResult dataclass and Analyzer config dict shape"
provides:
  - "generate_report(fused_result, question, config) -> AnalysisResult — single public entry point for Phase 8"
  - "to_markdown(result: AnalysisResult) -> str — portable Markdown serializer with ## headers, sources, optional warnings"
  - "report/__init__.py exports ReportError and generate_report"
affects:
  - "Phase 08 — Analyzer.analyze() calls generate_report() directly"

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "generate_report auto-upgrades max_tokens to 4000 when config value < 4000 (report needs higher token budget than identity task)"
    - "warnings passed through as list copy — callers cannot mutate FusedResult.warnings via AnalysisResult"
    - "to_markdown omits ## Charts and ## Warnings sections when empty — avoids blank headers"

key-files:
  created:
    - src/business_generator/report/export.py
  modified:
    - src/business_generator/report/__init__.py
    - tests/test_markdown_export.py
    - tests/test_report_schema.py

key-decisions:
  - "generate_report auto-upgrades max_tokens to 4000 when config value < 4000 — report generation needs higher token budget than identity task (500 is insufficient for 5-section structured output)"
  - "to_markdown does not include ## Charts or ## Warnings sections when those lists are empty — avoids dead sections that would confuse consumers"
  - "FusedResult.warnings copied with list() in generate_report — prevents caller mutation via shared reference"
  - "generate_report lets ReportError propagate uncaught — caller (Phase 8 Analyzer) decides retry/fallback policy"

patterns-established:
  - "Config override pattern: generate_report copies config dict and overrides max_tokens before passing to verifier — never mutates caller config"
  - "Markdown sections are optional — to_markdown only adds ## Charts and ## Warnings if the lists are non-empty"

requirements-completed: [REPORT-01, REPORT-02, REPORT-03, REPORT-04]

# Metrics
duration: 25min
completed: 2026-03-15
---

# Phase 6 Plan 05: Report Integration — generate_report() and to_markdown() Summary

**generate_report() orchestrating builder/verifier/charts into AnalysisResult plus to_markdown() Markdown serializer completing Phase 6 report pipeline**

## Performance

- **Duration:** ~25 min
- **Started:** 2026-03-15T20:30:00Z
- **Completed:** 2026-03-15T20:39:52Z
- **Tasks:** 3 (2 TDD auto + 1 human verification checkpoint)
- **Files modified:** 4

## Accomplishments

- Implemented `to_markdown(result: AnalysisResult) -> str` in `report/export.py` producing structured Markdown with `# Analysis Report` heading, narrative (with its `##` section headers), `## Sources` numbered list, optional `## Charts`, optional `## Warnings`
- Implemented `generate_report(fused_result, question, config)` in `report/__init__.py` orchestrating: `build_report_messages` → `call_with_citation_retry` → `extract_citation_indices` → `build_source_refs` → `extract_charts` → `AnalysisResult`
- Full Phase 6 test suite green: 175 passed, 5 skipped, 1 xpassed, 0 failures; human verification approved

## Task Commits

Each task was committed atomically:

1. **Task 1: Implement to_markdown in export.py** - `2aaac2d` (feat)
2. **Task 2: Wire generate_report() in report/__init__.py** - `61e8ee7` (feat)
3. **Task 3: Human verification — Phase 6 complete pipeline check** - `c827a78` (docs)

**Plan metadata:** _(see final commit below)_

_Note: TDD tasks may have multiple commits (test → feat → refactor)_

## Files Created/Modified

- `src/business_generator/report/export.py` — to_markdown() serializer; converts AnalysisResult to portable Markdown string
- `src/business_generator/report/__init__.py` — generate_report() wiring all Phase 6 submodules; exports ReportError and generate_report
- `tests/test_markdown_export.py` — stubs replaced with real tests: structure, warnings section, no-warnings-when-empty
- `tests/test_report_schema.py` — stubs replaced: test_generate_report_returns_analysis_result, test_warnings_passthrough (mock via litellm.completion patch)

## Decisions Made

- `generate_report` auto-upgrades `max_tokens` to 4000 when config carries a value < 4000. The identity task uses 500 tokens (sufficient for short JSON), but report generation requires 5 structured sections — 500 would be truncated.
- `to_markdown` skips `## Charts` and `## Warnings` sections entirely when those lists are empty. An empty `## Warnings` heading would mislead consumers into thinking warnings were possible but cleared.
- `FusedResult.warnings` copied with `list()` when assigned to `AnalysisResult.warnings` — prevents mutation side-effects if caller holds a reference to the original list.
- `ReportError` propagates uncaught from `generate_report` — Phase 8 Analyzer decides retry/abort policy; `generate_report` should not second-guess callers.

## Deviations from Plan

None — plan executed exactly as written.

## Issues Encountered

None.

## User Setup Required

None — no external service configuration required.

## Next Phase Readiness

- Phase 6 report pipeline is complete and importable: `from business_generator.report import generate_report, ReportError`
- `generate_report(fused_result, question, config)` is the entry point Phase 8 will call from `Analyzer.analyze()`
- All 5 Phase 6 test files green with no skips remaining
- No blockers for Phase 7 (FastAPI/Streamlit) or Phase 8 (Analyzer integration)

---
*Phase: 06-report-generation-citation-grounding*
*Completed: 2026-03-15*

## Self-Check: PASSED

- FOUND: .planning/phases/06-report-generation-citation-grounding/06-05-SUMMARY.md
- FOUND: src/business_generator/report/export.py
- FOUND: src/business_generator/report/__init__.py
- FOUND commit: 2aaac2d (Task 1 — to_markdown)
- FOUND commit: 61e8ee7 (Task 2 — generate_report)
- FOUND commit: c827a78 (Task 3 — human verification)
