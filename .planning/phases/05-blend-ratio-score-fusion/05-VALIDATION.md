---
phase: 5
slug: blend-ratio-score-fusion
status: draft
nyquist_compliant: false
wave_0_complete: false
created: 2026-03-15
---

# Phase 5 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest (installed, `[dev]` extras in `pyproject.toml`) |
| **Config file** | `pyproject.toml` — `[tool.pytest.ini_options]` with `asyncio_mode = "auto"` |
| **Quick run command** | `pytest tests/test_retrieval.py -x` |
| **Full suite command** | `pytest tests/ -x` |
| **Estimated runtime** | ~5 seconds |

---

## Sampling Rate

- **After every task commit:** Run `pytest tests/test_retrieval.py -x`
- **After every plan wave:** Run `pytest tests/ -x`
- **Before `/gsd:verify-work`:** Full suite must be green
- **Max feedback latency:** 5 seconds

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|-----------|-------------------|-------------|--------|
| 5-01-01 | 01 | 1 | BLEND-02 | unit | `pytest tests/test_retrieval.py::test_fuse_scores_formula -x` | ❌ W0 | ⬜ pending |
| 5-01-02 | 01 | 1 | BLEND-02 | unit | `pytest tests/test_retrieval.py::test_fuse_scores_sorted -x` | ❌ W0 | ⬜ pending |
| 5-01-03 | 01 | 1 | BLEND-02 | unit | `pytest tests/test_retrieval.py::test_chunk_count_trimmed_to_k -x` | ❌ W0 | ⬜ pending |
| 5-02-01 | 02 | 1 | BLEND-01 | unit | `pytest tests/test_retrieval.py::test_alpha_zero_returns_only_internal -x` | ❌ W0 | ⬜ pending |
| 5-02-02 | 02 | 1 | BLEND-01 | unit | `pytest tests/test_retrieval.py::test_alpha_one_returns_only_market -x` | ❌ W0 | ⬜ pending |
| 5-02-03 | 02 | 1 | BLEND-01 | unit | `pytest tests/test_retrieval.py::test_alpha_70_proportional_split -x` | ❌ W0 | ⬜ pending |
| 5-02-04 | 02 | 1 | BLEND-01 | unit | `pytest tests/test_retrieval.py::test_get_collection_status -x` | ❌ W0 | ⬜ pending |
| 5-02-05 | 02 | 1 | BLEND-02 | unit | `pytest tests/test_retrieval.py::test_empty_market_fallback -x` | ❌ W0 | ⬜ pending |
| 5-02-06 | 02 | 1 | BLEND-02 | unit | `pytest tests/test_retrieval.py::test_both_empty_raises -x` | ❌ W0 | ⬜ pending |
| 5-03-01 | 03 | 2 | BLEND-01 | integration | `pytest tests/test_retrieval.py -x -k integration` | ❌ W0 | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `tests/test_retrieval.py` — stubs for all BLEND-01 and BLEND-02 behaviors above
- [ ] `tests/conftest.py` additions — `market_data` fixture parallel to existing `internal_docs` fixture; `chroma_dual_collections` fixture providing both collections pre-populated for integration-style unit tests

*Existing infrastructure covers framework — pytest already in `pyproject.toml` dev extras.*

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Source distribution visible in source panel at intermediate alpha | BLEND-01 | Requires UI/CLI rendering of source panel | Run `query_fused("test query", alpha=0.7, k=10)` and inspect `FusedResult.chunks` — verify ~70% are `source_collection="market_data"` |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 5s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
