---
phase: 8
slug: python-sdk
status: draft
nyquist_compliant: false
wave_0_complete: false
created: 2026-03-16
---

# Phase 8 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest with pytest-asyncio (auto mode) |
| **Config file** | `pyproject.toml` — `[tool.pytest.ini_options]` |
| **Quick run command** | `python -m pytest tests/test_sdk_analyzer.py tests/test_analyzer_contract.py -x -q` |
| **Full suite command** | `python -m pytest tests/ -q` |
| **Estimated runtime** | ~30 seconds (full suite) |

---

## Sampling Rate

- **After every task commit:** Run `python -m pytest tests/test_sdk_analyzer.py tests/test_analyzer_contract.py -x -q`
- **After every plan wave:** Run `python -m pytest tests/ -q`
- **Before `/gsd:verify-work`:** Full suite must be green (206+ passing)
- **Max feedback latency:** ~30 seconds

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|-----------|-------------------|-------------|--------|
| 8-01-01 | 01 | 1 | SDK-01 | unit | `python -m pytest tests/test_sdk_imports.py -x -q` | ❌ W0 | ⬜ pending |
| 8-01-02 | 01 | 1 | SDK-01 | smoke | `python -m build && pip install dist/*.whl --dry-run` | ❌ W0 | ⬜ pending |
| 8-02-01 | 02 | 1 | SDK-02 | unit | `python -m pytest tests/test_sdk_analyzer.py::test_analyze_returns_typed_result -x -q` | ❌ W0 | ⬜ pending |
| 8-02-02 | 02 | 1 | SDK-04 | unit | `python -m pytest tests/test_sdk_analyzer.py::test_analyze_in_running_loop -x -q` | ❌ W0 | ⬜ pending |
| 8-02-03 | 02 | 1 | SDK-04 | unit | `python -m pytest tests/test_sdk_analyzer.py::test_async_analyzer -x -q` | ❌ W0 | ⬜ pending |
| 8-03-01 | 03 | 2 | SDK-04 | integration | `python -m pytest tests/test_sdk_analyzer.py::test_full_pipeline_mocked -x -q` | ❌ W0 | ⬜ pending |
| 8-04-01 | 04 | 2 | SDK-04 | integration | `OLLAMA_ENABLED=1 python -m pytest tests/test_sdk_integration_ollama.py -m integration -x -q` | ❌ W0 | ⬜ pending |
| 8-05-01 | 05 | 3 | SDK-01 | manual | Jupyter notebook runs end-to-end | ❌ W0 | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `tests/test_sdk_analyzer.py` — unit stubs for `Analyzer.analyze()`, `AsyncAnalyzer`, Jupyter compat, deserialization
- [ ] `tests/test_sdk_imports.py` — top-level import smoke tests for `__init__.py` re-exports
- [ ] `tests/test_sdk_integration_ollama.py` — Ollama end-to-end integration (addresses STATE.md blocker)

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| `examples/hello_world.ipynb` runs end-to-end without modification | SDK-01, SDK-04 | Jupyter kernel execution requires interactive environment | Open notebook, Kernel → Restart & Run All, verify all cells execute without error |
| `examples/advanced_blend.ipynb` demonstrates blend ratio variation | SDK-04 | Jupyter kernel execution requires interactive environment | Open notebook, Kernel → Restart & Run All, verify `blend_ratio=0.3` and `0.7` cells both produce `AnalysisResult` |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 30s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
