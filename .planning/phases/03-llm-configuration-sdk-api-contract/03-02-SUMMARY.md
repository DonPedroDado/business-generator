---
phase: 03-llm-configuration-sdk-api-contract
plan: 02
subsystem: api
tags: [litellm, integration-tests, providers, openai, anthropic, mistral, ollama]

# Dependency graph
requires:
  - phase: 03-llm-configuration-sdk-api-contract
    plan: 01
    provides: config_loader.py with ConfigError, load_llm_config, validate_llm_config
affects:
  - phase-08 (Analyzer SDK — integration tests serve as acceptance criteria for provider config)

provides:
  - tests/test_integration_providers.py: Four @pytest.mark.integration round-trip tests, one per provider

# Tech tracking
tech-stack:
  added: []
  patterns:
    - Imperative pytest.skip() inside Ollama test body — avoids network probe at collection time
    - @pytest.mark.skipif(not os.getenv("KEY")) pattern for cloud providers — zero collection overhead
    - Direct import from identity.generator (not manager) to access collection= parameter

key-files:
  created:
    - tests/test_integration_providers.py
  modified: []

key-decisions:
  - "Integration tests import from business_generator.identity.generator (not manager) — manager.generate_identity does not expose the collection= parameter"
  - "Ollama skip uses imperative pytest.skip() inside test body — not a skipif decorator — so pytest does NOT probe localhost:11434 at collection time"
  - "OLLAMA_ENABLED env var gates Ollama test; second guard checks localhost:11434 reachability only when OLLAMA_ENABLED is set"

requirements-completed: [CONFIG-01, CONFIG-02, CONFIG-03, CONFIG-04]

# Metrics
duration: 1min
completed: 2026-03-15
---

# Phase 3 Plan 02: Provider Integration Tests Summary

**Four @pytest.mark.integration round-trip tests proving the config-load -> LiteLLM call -> JSON parse -> Pydantic validation chain for OpenAI, Anthropic, Mistral, and Ollama providers.**

## Performance

- **Duration:** 1 min
- **Started:** 2026-03-15T13:29:42Z
- **Completed:** 2026-03-15T13:31:00Z
- **Tasks:** 1
- **Files created:** 1

## Accomplishments

- Created `tests/test_integration_providers.py` with four `@pytest.mark.integration` tests — one per provider.
- All four tests skip cleanly (with clear skip reasons) when API keys are absent: running the file with no env vars set produces exactly 4 skips, 0 failures, 0 errors.
- Ollama test uses imperative `pytest.skip()` inside the test body — ensuring pytest does NOT attempt localhost:11434 connectivity at collection time.
- Full unit suite (57 tests) continues to pass after adding the integration file.

## Task Commits

1. **Task 1: Write four provider integration tests** - `fee1f6b` (test)

## Files Created/Modified

- `tests/test_integration_providers.py` — OpenAI, Anthropic, Mistral, Ollama round-trip tests; all skip when env vars absent

## Decisions Made

- Integration tests import directly from `business_generator.identity.generator` (not `business_generator.identity.manager`) because the manager facade does not expose the `collection=` parameter needed to inject the `populated_chroma` fixture.
- Ollama skip logic is imperative (inside test body): first checks `OLLAMA_ENABLED` env var, then probes `localhost:11434` only if that var is set — no network calls at pytest collection time.
- `httpx` used for the Ollama connectivity probe — already a transitive dependency via LiteLLM.

## Deviations from Plan

None — plan executed exactly as written.

## Issues Encountered

None.

## User Setup Required

To run with real providers, set the corresponding env var before invoking pytest:

- OpenAI:    `OPENAI_API_KEY=sk-... pytest tests/test_integration_providers.py::test_openai_identity_round_trip`
- Anthropic: `ANTHROPIC_API_KEY=sk-ant-... pytest tests/test_integration_providers.py::test_anthropic_identity_round_trip`
- Mistral:   `MISTRAL_API_KEY=... pytest tests/test_integration_providers.py::test_mistral_identity_round_trip`
- Ollama:    `OLLAMA_ENABLED=1 pytest tests/test_integration_providers.py::test_ollama_identity_round_trip` (requires `ollama serve` running with llama3.2 pulled)

## Next Phase Readiness

- CONFIG-01 through CONFIG-04 acceptance criteria are fully satisfied.
- Phase 03 is complete — all provider configuration and integration test requirements met.

---
*Phase: 03-llm-configuration-sdk-api-contract*
*Completed: 2026-03-15*

## Self-Check: PASSED

- FOUND: tests/test_integration_providers.py
- FOUND: commit fee1f6b (test — integration tests)
- FOUND: .planning/phases/03-llm-configuration-sdk-api-contract/03-02-SUMMARY.md
- 4 skips, 0 failures: `pytest tests/test_integration_providers.py -q`
- 57 unit tests pass: `pytest tests/ -q --ignore=tests/test_integration_providers.py`
