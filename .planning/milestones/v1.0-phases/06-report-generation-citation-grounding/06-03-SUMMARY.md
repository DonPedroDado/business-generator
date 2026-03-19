---
phase: 06-report-generation-citation-grounding
plan: 03
subsystem: report
tags: [citation-grounding, verifier, regex, litellm, retry-loop, tdd, report]

# Dependency graph
requires:
  - phase: 06-01
    provides: ReportError class in report/__init__.py
  - phase: 03-llm-configuration-sdk-api-contract
    provides: _build_litellm_kwargs for LiteLLM call construction
provides:
  - extract_citation_indices: regex set extraction of [N] citations from text
  - verify_citations: range check returning phantom indices outside 1..chunk_count
  - call_with_citation_retry: LLM call loop with corrective retry and ReportError hard-reject
affects:
  - 06-05 (generate_report calls call_with_citation_retry instead of bare litellm.completion)
  - Phase 8 (Analyzer.analyze() uses verifier to enforce citation grounding)

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "Pure-function verifier: verifier.py has no state or I/O — all LLM traffic isolated in call_with_citation_retry"
    - "Immutable retry: call_with_citation_retry builds a new list on every retry (list concatenation) — original messages never mutated"
    - "Hard-reject path: ReportError after max_retries prevents callers from silently swallowing phantom citations"

key-files:
  created:
    - src/business_generator/report/verifier.py
  modified:
    - tests/test_citation_verifier.py

key-decisions:
  - "verify_citations returns [] for empty text — no-citation narratives are valid at verifier layer; citation presence enforcement deferred to generate_report in 06-05"
  - "Retry appends assistant + user messages via list concatenation (not .append) — guarantees original list immutability without defensive copy"
  - "max_retries=2 default means 3 total LLM calls (attempt 0, 1, 2) before ReportError — per CONTEXT.md locked decision"
  - "Retry instruction format exactly: 'You cited {phantoms} but only sources [1]–[{chunk_count}] exist. Revise to cite only valid sources.' — matches locked format in CONTEXT.md"

patterns-established:
  - "Patch path for verifier LLM calls: business_generator.report.verifier.litellm.completion"
  - "_make_litellm_response helper for building mock LLM responses in tests"

requirements-completed: [REPORT-02, REPORT-04]

# Metrics
duration: 3min
completed: 2026-03-15
---

# Phase 6 Plan 03: Citation Verifier Summary

**Regex citation extraction + range-check verifier + LLM retry loop with corrective prompt — phantom citations now hard-rejected via ReportError after 2 retries**

## Performance

- **Duration:** 3 min
- **Started:** 2026-03-15T20:27:08Z
- **Completed:** 2026-03-15T20:30:00Z
- **Tasks:** 2
- **Files modified:** 2

## Accomplishments
- Created src/business_generator/report/verifier.py with all three functions: extract_citation_indices, verify_citations, call_with_citation_retry
- Replaced all 3 Wave 0 skipped stubs in test_citation_verifier.py with 15 real passing tests (zero skips remain)
- extract_citation_indices uses re.findall with set comprehension — deduplicates repeated citations by construction
- verify_citations enforces 1..chunk_count range; [0] and indices above chunk_count are both classified as phantoms
- call_with_citation_retry builds corrective retry instruction and appends to new list per attempt — never mutates original messages

## Task Commits

Each task was committed atomically:

1. **Task 1: Implement verifier.py — extract_citation_indices and verify_citations** - `f21e235` (feat)
2. **Task 2: Replace retry stubs with real call_with_citation_retry tests** - `e8ccd30` (test)

**Plan metadata:** (docs commit — see below)

_Note: call_with_citation_retry was implemented alongside Task 1 functions since it shares the same module. Task 2 focus was the 5 retry/max-retry/mutation tests._

## Files Created/Modified
- `src/business_generator/report/verifier.py` - New module: extract_citation_indices, verify_citations, call_with_citation_retry
- `tests/test_citation_verifier.py` - All 3 Wave 0 stubs replaced with 15 real tests; litellm.completion mocked via unittest.mock.patch

## Decisions Made
- verify_citations returns [] for empty/no-citation narratives — this is valid at the verifier layer; 06-05 enforces that SOME citations must exist in generate_report
- Immutability via list concatenation (`current_messages = current_messages + [...]`) not `.append()` — no defensive copy needed
- Retry instruction matches CONTEXT.md locked format exactly: `"You cited {phantoms} but only sources [1]–[{chunk_count}] exist. Revise to cite only valid sources."`

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered
None.

## User Setup Required
None - no external service configuration required.

## Next Phase Readiness
- verifier.py is fully implemented and tested — 06-05 (generate_report wiring) can import and call call_with_citation_retry
- 15 green tests provide regression coverage for all verifier behaviour
- Mock pattern established: patch "business_generator.report.verifier.litellm.completion" for any test needing LLM isolation

---
*Phase: 06-report-generation-citation-grounding*
*Completed: 2026-03-15*

## Self-Check: PASSED

All files verified present. All commits verified in git history.
- src/business_generator/report/verifier.py: FOUND
- tests/test_citation_verifier.py: FOUND
- commit f21e235: FOUND
- commit e8ccd30: FOUND
