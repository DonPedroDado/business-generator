---
phase: 03-llm-configuration-sdk-api-contract
plan: 03
subsystem: api
tags: [analyzer, sdk-contract, dataclasses, tdd, litellm]

# Dependency graph
requires:
  - phase: 03-01
    provides: config_loader.py with ConfigError and validate_llm_config

provides:
  - src/business_generator/analyzer.py: Analyzer stub, AnalysisResult, SourceRef, ChartSpec dataclasses
  - Locked public API contract for Phase 8 LLM analysis implementation
  - ConfigError fires at Analyzer.__init__ for missing/empty api_key (non-ollama providers)

affects:
  - phase-08 (fills in Analyzer.analyze() body — signatures must remain identical)

# Tech tracking
tech-stack:
  added: []
  patterns:
    - Analyzer stub pattern: full type annotations + docstrings lock the contract before implementation
    - ConfigError at __init__: validation never deferred to analyze() — callers discover bad config immediately
    - @dataclass pattern: follows IdentityResult convention (dataclass, not Pydantic)
    - Empty api_key check in Analyzer.__init__ supplements validate_llm_config (which only checks key presence)

key-files:
  created:
    - src/business_generator/analyzer.py
    - tests/test_analyzer_contract.py
  modified: []

key-decisions:
  - "Analyzer.__init__ checks empty api_key before calling validate_llm_config — validate_llm_config only checks key presence, not empty values"
  - "analyze() body is exactly raise NotImplementedError('Phase 8 implementation') — Phase 8 fills this in without changing signatures"
  - "AnalysisResult.sources and charts_data use field(default_factory=list) — mutable defaults require factory"
  - "blend_ratio stored in self._config dict (not self.blend_ratio) — consistent with how config is passed through LiteLLM kwargs builder"

patterns-established:
  - "SDK contract stub: define full signatures + docstrings with NotImplementedError bodies; Phase N fills in bodies without changing signatures"
  - "Eager validation: all config validation in __init__, never in method bodies — callers get ConfigError at construction time"

requirements-completed: [SDK-03]

# Metrics
duration: 4min
completed: 2026-03-15
---

# Phase 3 Plan 03: Analyzer SDK Stub — API Contract Summary

**Analyzer class stub with AnalysisResult/SourceRef/ChartSpec dataclasses locking the Phase 8 LLM analysis API contract via TDD — ConfigError at init, NotImplementedError on analyze()**

## Performance

- **Duration:** 4 min
- **Started:** 2026-03-15T13:32:33Z
- **Completed:** 2026-03-15T13:36:00Z
- **Tasks:** 2
- **Files modified:** 2

## Accomplishments

- Created `src/business_generator/analyzer.py` exporting Analyzer, AnalysisResult, SourceRef, ChartSpec — locked public API contract before Phase 8 implementation
- Implemented ConfigError at `__init__` for empty/missing api_key (non-ollama providers) — validation never deferred to analyze()
- 8 contract tests pass GREEN; full unit suite grows from 57 to 65 passing tests

## Task Commits

Each task was committed atomically:

1. **Task 1: Write analyzer contract test stubs (TDD RED)** - `65b8baa` (test)
2. **Task 2: Implement Analyzer stub and result dataclasses (TDD GREEN)** - `6d86116` (feat)

**Plan metadata:** (docs commit — created after summary)

_Note: TDD tasks have two commits (test RED → feat GREEN)_

## Files Created/Modified

- `src/business_generator/analyzer.py` — Analyzer stub with full type annotations/docstrings; SourceRef, ChartSpec, AnalysisResult dataclasses; ConfigError at __init__; NotImplementedError in analyze()
- `tests/test_analyzer_contract.py` — 8 contract tests: dataclass field shapes, valid init, empty api_key raises ConfigError, default values, analyze() raises NotImplementedError

## Decisions Made

- Analyzer.__init__ performs an explicit empty api_key check before calling validate_llm_config because validate_llm_config only checks for key presence (not empty string values). This is required so ConfigError fires immediately for `api_key=""`.
- analyze() body is exactly `raise NotImplementedError("Phase 8 implementation")` — no placeholder logic that could create wrong assumptions.
- AnalysisResult.sources and charts_data use `field(default_factory=list)` — required for mutable dataclass defaults.
- blend_ratio stored in `self._config` dict rather than as a separate instance attribute — keeps all config parameters in one place for future `_build_litellm_kwargs` pass-through.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] Added empty api_key guard in Analyzer.__init__**
- **Found during:** Task 2 (TDD GREEN iteration)
- **Issue:** `validate_llm_config` checks `required - set(config.keys())` — an empty string `api_key=""` is present in the dict so the required-key check passes. This meant `Analyzer(provider="openai", api_key="", model="gpt-4o")` did not raise ConfigError, failing `test_analyzer_empty_api_key_raises_config_error`.
- **Fix:** Added explicit guard `if provider != "ollama" and not api_key: raise ConfigError(...)` before calling `validate_llm_config`. Ollama is excluded because validate_llm_config already handles ollama's empty/None api_key by setting it to the string `'ollama'`.
- **Files modified:** `src/business_generator/analyzer.py`
- **Verification:** All 8 contract tests pass; full suite 65 passed.
- **Committed in:** `6d86116` (Task 2 feat commit)

---

**Total deviations:** 1 auto-fixed (Rule 1 - Bug)
**Impact on plan:** Required for correctness — must_haves specified ConfigError for empty api_key. No scope creep.

## Issues Encountered

None beyond the auto-fixed deviation above.

## User Setup Required

None — no external service configuration required.

## Next Phase Readiness

- `src/business_generator/analyzer.py` exports Analyzer, AnalysisResult, SourceRef, ChartSpec — Phase 8 has a stable import surface.
- Analyzer signatures are locked: `(self, provider, api_key, model, temperature=0.3, max_tokens=2000, timeout_seconds=60, base_url=None, blend_ratio=0.5)` and `analyze(question: str) -> AnalysisResult`
- Phase 3 is fully complete (3/3 plans done): config_loader, provider integration tests, and SDK stub.
- All 65 unit tests pass: `pytest tests/ -q --ignore=tests/test_integration_providers.py`

---
*Phase: 03-llm-configuration-sdk-api-contract*
*Completed: 2026-03-15*

## Self-Check: PASSED

- FOUND: src/business_generator/analyzer.py
- FOUND: tests/test_analyzer_contract.py
- FOUND: .planning/phases/03-llm-configuration-sdk-api-contract/03-03-SUMMARY.md
- FOUND: commit 65b8baa (test RED)
- FOUND: commit 6d86116 (feat GREEN)
- 65 unit tests pass: `pytest tests/ -q --ignore=tests/test_integration_providers.py`
