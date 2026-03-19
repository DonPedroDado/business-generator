---
phase: 10
slug: sse-client-fault-tolerance
status: draft
nyquist_compliant: false
wave_0_complete: false
created: 2026-03-17
---

# Phase 10 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest + `asyncio_mode = "auto"` |
| **Config file** | `pyproject.toml` — `[tool.pytest.ini_options]` |
| **Quick run command** | `pytest tests/test_sse_client.py -x -q` |
| **Full suite command** | `pytest tests/ -x -q` |
| **Estimated runtime** | ~5 seconds |

---

## Sampling Rate

- **After every task commit:** Run `pytest tests/test_sse_client.py -x -q`
- **After every plan wave:** Run `pytest tests/ -x -q`
- **Before `/gsd:verify-work`:** Full suite must be green
- **Max feedback latency:** ~5 seconds

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|-----------|-------------------|-------------|--------|
| 10-01-01 | 01 | 1 | DASH-05, SIGNAL-01..06 | unit | `pytest tests/test_sse_client.py -x -q` | ❌ Wave 0 | ⬜ pending |
| 10-01-02 | 01 | 1 | DASH-05, SIGNAL-01..06 | unit | `pytest tests/test_sse_client.py::test_partial_failure_completes -x` | ❌ Wave 0 | ⬜ pending |
| 10-01-03 | 01 | 1 | DASH-05 | unit | `pytest tests/test_sse_client.py::test_terminal_error_raises -x` | ❌ Wave 0 | ⬜ pending |
| 10-01-04 | 01 | 1 | DASH-05 | unit | `pytest tests/test_sse_client.py::test_incomplete_stream_raises -x` | ❌ Wave 0 | ⬜ pending |
| 10-01-05 | 01 | 1 | SIGNAL-01..06 | unit | `pytest tests/test_sse_client.py::test_stage_log_updates_during_stream -x` | ❌ Wave 0 | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `tests/test_sse_client.py` — covers DASH-05, SIGNAL-01 through SIGNAL-06 (all 4 scenarios)

*No framework install needed — pytest already installed and configured in `pyproject.toml`.*

---

## Manual-Only Verifications

*All phase behaviors have automated verification.*

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 10s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
