---
phase: 3
slug: llm-configuration-sdk-api-contract
status: draft
nyquist_compliant: false
wave_0_complete: false
created: 2026-03-15
---

# Phase 3 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest (current, dev dep) |
| **Config file** | `pyproject.toml` `[tool.pytest.ini_options]` |
| **Quick run command** | `pytest tests/test_config_loader.py tests/test_analyzer_contract.py -x -q` |
| **Full suite command** | `pytest tests/ -q --ignore=tests/test_integration_providers.py` |
| **Estimated runtime** | ~5 seconds (unit suite; integration tests excluded from full run) |

---

## Sampling Rate

- **After every task commit:** Run `pytest tests/test_config_loader.py tests/test_analyzer_contract.py -x -q`
- **After every plan wave:** Run `pytest tests/ -q --ignore=tests/test_integration_providers.py`
- **Before `/gsd:verify-work`:** Full suite must be green (integration excluded unless API keys present)
- **Max feedback latency:** ~5 seconds

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|-----------|-------------------|-------------|--------|
| 3-01-01 | 01 | 0 | CONFIG-01..04 | unit | `pytest tests/test_config_loader.py -x -q` | ❌ W0 | ⬜ pending |
| 3-01-02 | 01 | 1 | CONFIG-01..04 | unit | `pytest tests/test_config_loader.py -x -q` | ❌ W0 | ⬜ pending |
| 3-01-03 | 01 | 1 | CONFIG-01..04 | unit | `pytest tests/test_config_loader.py -x -q` | ❌ W0 | ⬜ pending |
| 3-02-01 | 02 | 0 | CONFIG-01 | integration | `pytest tests/test_integration_providers.py::test_openai_identity_round_trip -x` | ❌ W0 | ⬜ pending |
| 3-02-02 | 02 | 1 | CONFIG-01 | integration | `pytest tests/test_integration_providers.py::test_openai_identity_round_trip -x` | ❌ W0 | ⬜ pending |
| 3-02-03 | 02 | 1 | CONFIG-02 | integration | `pytest tests/test_integration_providers.py::test_anthropic_identity_round_trip -x` | ❌ W0 | ⬜ pending |
| 3-02-04 | 02 | 1 | CONFIG-03 | integration | `pytest tests/test_integration_providers.py::test_mistral_identity_round_trip -x` | ❌ W0 | ⬜ pending |
| 3-02-05 | 02 | 1 | CONFIG-04 | integration | `pytest tests/test_integration_providers.py::test_ollama_identity_round_trip -x` | ❌ W0 | ⬜ pending |
| 3-03-01 | 03 | 0 | SDK-03 | unit | `pytest tests/test_analyzer_contract.py -x -q` | ❌ W0 | ⬜ pending |
| 3-03-02 | 03 | 1 | SDK-03 | unit | `pytest tests/test_analyzer_contract.py -x -q` | ❌ W0 | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `tests/test_config_loader.py` — stubs for CONFIG-01..04 (env var resolution, ConfigError, validate_llm_config)
- [ ] `tests/test_analyzer_contract.py` — stubs for SDK-03 (Analyzer init, ConfigError raised, analyze() raises NotImplementedError, result types importable)
- [ ] `tests/test_integration_providers.py` — `@pytest.mark.integration` stubs for CONFIG-01..04 round trips (skipped by default)
- [ ] `pyproject.toml` — register `integration` marker in `[tool.pytest.ini_options]` to suppress PytestUnknownMarkWarning
- [ ] Fix `tests/test_identity_generator.py` — change `from tests.conftest import mock_llm_response` to conftest fixture (pre-existing import error blocks test collection)

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Ollama local inference end-to-end | CONFIG-04 | Requires Ollama running locally with a model pulled | Start Ollama, set `OLLAMA_ENABLED=true`, run `pytest tests/test_integration_providers.py::test_ollama_identity_round_trip -x` |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 10s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
