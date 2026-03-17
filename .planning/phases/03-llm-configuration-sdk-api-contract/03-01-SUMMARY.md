---
phase: 03-llm-configuration-sdk-api-contract
plan: 01
subsystem: api
tags: [litellm, config, env-vars, provider-resolution]

# Dependency graph
requires:
  - phase: 02-company-identity-pin
    provides: identity/generator.py with local load_llm_config/validate_llm_config (refactored here)
provides:
  - config_loader.py: ConfigError, load_llm_config, validate_llm_config, _build_model_string, _build_litellm_kwargs
  - Provider-matched env var resolution (no last-write-wins bug)
  - validate_llm_config raises ConfigError (not returns str)
  - identity/generator.py refactored to import from config_loader
affects:
  - 03-02 (provider integration tests depend on config_loader)
  - phase-08 (SDK uses config_loader as entry point)

# Tech tracking
tech-stack:
  added: []
  patterns:
    - _PROVIDER_ENV_KEY_MAP dict drives provider-to-env-var lookup — extensible without if/elif
    - validate_llm_config raises ConfigError (never returns str) — callers use try/except
    - timeout_seconds config key maps to litellm timeout param — prevents silent kwargs mismatch

key-files:
  created:
    - src/business_generator/config_loader.py
    - tests/test_config_loader.py
  modified:
    - src/business_generator/identity/generator.py
    - tests/test_identity_generator.py
    - pyproject.toml

key-decisions:
  - "_PROVIDER_ENV_KEY_MAP maps provider name to env var — ollama intentionally absent (defaults to string 'ollama' in validate)"
  - "validate_llm_config returns None (not str|None) — raises ConfigError so callers must use try/except"
  - "_call_llm in generator.py keeps fixed max_tokens=500, temperature=0.1 — identity task params, not general LLM kwargs"
  - "pyproject.toml markers=[integration] registered to suppress PytestUnknownMarkWarning for Plan 02 integration tests"

patterns-established:
  - "Provider env var resolution: load_llm_config reads provider first, then resolves api_key from _PROVIDER_ENV_KEY_MAP[provider]"
  - "Config error handling: validate_llm_config raises ConfigError; callers wrap in try/except and return IdentityResult(LLM_ERROR)"

requirements-completed: [CONFIG-01, CONFIG-02, CONFIG-03, CONFIG-04]

# Metrics
duration: 3min
completed: 2026-03-15
---

# Phase 3 Plan 01: config_loader.py — Provider-matched env var resolution and ConfigError Summary

**Shared config_loader.py with provider-matched API key resolution (_PROVIDER_ENV_KEY_MAP), ConfigError raise semantics, and timeout_seconds→timeout mapping for litellm.completion()**

## Performance

- **Duration:** 3 min
- **Started:** 2026-03-15T13:25:00Z
- **Completed:** 2026-03-15T13:28:00Z
- **Tasks:** 2
- **Files modified:** 5

## Accomplishments

- Created config_loader.py exporting ConfigError, load_llm_config, validate_llm_config, _build_model_string, _build_litellm_kwargs — fixes the last-write-wins env var bug from identity/generator.py
- Refactored identity/generator.py to import all config functions from config_loader — no duplicated definitions remain
- Fixed pre-existing import error in test_identity_generator.py (removed broken `from tests.conftest import mock_llm_response`) — pytest collection now succeeds

## Task Commits

Each task was committed atomically:

1. **Task 1: Write test stubs for config_loader unit tests (TDD RED)** - `0a94671` (test)
2. **Task 2: Implement config_loader.py and refactor generator.py (TDD GREEN)** - `34047de` (feat)

**Plan metadata:** (docs commit — created after summary)

_Note: TDD tasks have two commits (test RED → feat GREEN)_

## Files Created/Modified

- `src/business_generator/config_loader.py` — ConfigError, load_llm_config (provider-matched resolution), validate_llm_config (raises ConfigError), _build_model_string, _build_litellm_kwargs (timeout mapping)
- `src/business_generator/identity/generator.py` — Removed local load_llm_config/validate_llm_config/_build_model_string; imports from config_loader; try/except ConfigError replaces error-string check
- `tests/test_config_loader.py` — 15 unit tests covering CONFIG-01..04 env var resolution and ConfigError
- `tests/test_identity_generator.py` — Removed broken conftest import; added inline mock_llm_response helper
- `pyproject.toml` — Added integration marker to [tool.pytest.ini_options]

## Decisions Made

- _PROVIDER_ENV_KEY_MAP maps provider name to env var; ollama intentionally absent — defaults to the string 'ollama' in validate_llm_config rather than requiring an env var.
- validate_llm_config returns None, raises ConfigError — callers use try/except instead of checking a returned string.
- _call_llm in generator.py keeps its own fixed kwargs (max_tokens=500, temperature=0.1) rather than using _build_litellm_kwargs — identity extraction task has specific parameter requirements.
- pyproject.toml markers entry added now to suppress PytestUnknownMarkWarning that will appear when Plan 02 integration tests are collected.

## Deviations from Plan

None — plan executed exactly as written.

## Issues Encountered

None.

## User Setup Required

None — no external service configuration required.

## Next Phase Readiness

- config_loader.py is the stable foundation Plan 02 (provider integration tests) depends on.
- load_llm_config + validate_llm_config contract is locked: Plan 02 integration tests mock or call these directly.
- All 57 unit tests pass: `pytest tests/ -q --ignore=tests/test_integration_providers.py`

---
*Phase: 03-llm-configuration-sdk-api-contract*
*Completed: 2026-03-15*

## Self-Check: PASSED

- FOUND: src/business_generator/config_loader.py
- FOUND: tests/test_config_loader.py
- FOUND: .planning/phases/03-llm-configuration-sdk-api-contract/03-01-SUMMARY.md
- FOUND: commit 0a94671 (test RED)
- FOUND: commit 34047de (feat GREEN)
- 57 unit tests pass: `pytest tests/ -q --ignore=tests/test_integration_providers.py`
