---
phase: 06-report-generation-citation-grounding
plan: 02
subsystem: report
tags: [prompt-builder, llm, citation, parse-sections, source-refs, tdd]

# Dependency graph
requires:
  - phase: 05-blend-ratio-score-fusion
    provides: FusedChunk dataclass (text, source_collection, doc_id, metadata) consumed by build_report_messages
  - phase: 02-company-identity-pin
    provides: inject_identity() — prepends approved identity pin at primacy position
  - phase: 03-llm-configuration-sdk-api-contract
    provides: SourceRef dataclass used in build_source_refs return type
  - phase: 06-01
    provides: Wave 0 test stubs in test_llm_prompt.py and report package skeleton
provides:
  - build_report_messages: numbered-chunk LLM prompt with [Market Signal]/[Internal Doc] labels and identity pin
  - parse_sections: splits LLM Markdown on ## headers into 5-key section dict
  - build_source_refs: maps 1-based cited indices to SourceRef with excerpt and label fallback
  - SECTION_NAMES: ordered list of 5 exact section name strings (module-level constant)
affects:
  - 06-05 (generate_report wiring uses build_report_messages, parse_sections, build_source_refs)
  - Phase 8 (Analyzer.analyze() body calls these functions to build LLM call and parse response)

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "Pure function module pattern: builder.py has zero side effects — all I/O isolated in identity store and LiteLLM call"
    - "inject_identity delegation: builder never touches SQLite — passes messages to inject_identity which pulls from approved store"
    - "Source label fallback chain: source_url → source → doc_id (mirrors ChromaDB metadata defaults from Phase 4)"

key-files:
  created:
    - src/business_generator/report/builder.py
  modified:
    - tests/test_llm_prompt.py

key-decisions:
  - "No identity= kwarg passed to inject_identity — let it pull from the approved store per established pattern (Phase 02-03 decision)"
  - "parse_sections ignores text before first recognised ## header — LLM preamble text is discarded silently"
  - "build_source_refs returns empty list for empty cited_indices — not an error condition"
  - "unittest.mock.patch used to bypass inject_identity SQLite dependency in all prompt builder tests"

patterns-established:
  - "Wave 0 stub replacement: all 5 skipped stubs replaced with 14 real tests (9 new tests added beyond 1:1 stub replacement)"

requirements-completed: [REPORT-01, REPORT-02]

# Metrics
duration: 7min
completed: 2026-03-15
---

# Phase 6 Plan 02: Report Prompt Builder Summary

**Numbered-chunk LLM prompt builder with [Market Signal]/[Internal Doc] collection labels, 5-section Markdown parser, and 1-based SourceRef index mapper — all pure functions wiring FusedChunk to LLM input/output**

## Performance

- **Duration:** 7 min
- **Started:** 2026-03-15T20:23:16Z
- **Completed:** 2026-03-15T20:30:00Z
- **Tasks:** 2
- **Files modified:** 2

## Accomplishments
- Created src/business_generator/report/builder.py with build_report_messages, parse_sections, build_source_refs, and SECTION_NAMES
- Replaced all 5 Wave 0 skipped stubs in test_llm_prompt.py with 14 real passing tests (zero skips remain)
- build_report_messages correctly labels market_data chunks as [Market Signal] and internal_docs as [Internal Doc], calls inject_identity for primacy-position identity pin
- parse_sections splits on "## " headers and returns all 5 SECTION_NAMES keys with empty-string default for missing sections
- build_source_refs maps 1-based indices with source_url -> source -> doc_id label fallback and 200-char excerpt truncation
- Full test suite: 139 passed, 14 skipped, 0 failures (up from 125 passed baseline)

## Task Commits

Each task was committed atomically:

1. **Task 1+2: Implement builder.py with all three functions and replace Wave 0 stubs** - `fb5782b` (feat)

**Plan metadata:** (docs commit — see below)

_Note: Both TDD tasks implemented in a single pass since build_source_refs is additive to the same module. RED confirmed for all tests before GREEN implementation._

## Files Created/Modified
- `src/business_generator/report/builder.py` - New module: SECTION_NAMES, build_report_messages, parse_sections, build_source_refs
- `tests/test_llm_prompt.py` - All 5 Wave 0 stubs replaced with 14 real tests; inject_identity mocked via unittest.mock.patch

## Decisions Made
- No identity= kwarg passed to inject_identity — consistent with Phase 02-03 pattern; builder is not responsible for identity retrieval
- parse_sections silently discards text before the first recognised ## header — LLM preamble or thinking text does not corrupt sections
- unittest.mock.patch targets business_generator.report.builder.inject_identity — patches the name in the builder module's namespace, not the source module

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered
None.

## User Setup Required
None - no external service configuration required.

## Next Phase Readiness
- builder.py is fully implemented — 06-05 (generate_report wiring) can import and call all three functions
- 14 green tests provide regression coverage for all builder behaviour
- SECTION_NAMES constant is importable for any module that needs the canonical section list
- inject_identity mock pattern established in tests — reusable for Phase 8 integration tests

---
*Phase: 06-report-generation-citation-grounding*
*Completed: 2026-03-15*

## Self-Check: PASSED

All files verified present. All commits verified in git history.
- src/business_generator/report/builder.py: FOUND
- tests/test_llm_prompt.py: FOUND
- commit fb5782b: FOUND
