---
phase: 9
slug: dashboard-identity-generation
status: draft
nyquist_compliant: false
wave_0_complete: false
created: 2026-03-17
---

# Phase 9 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest (existing, all phases) |
| **Config file** | `pyproject.toml` |
| **Quick run command** | `pytest tests/test_identity_panel.py -x` |
| **Full suite command** | `pytest tests/ -x` |
| **Estimated runtime** | ~10 seconds |

---

## Sampling Rate

- **After every task commit:** Run `pytest tests/test_identity_panel.py -x`
- **After every plan wave:** Run `pytest tests/ -x`
- **Before `/gsd:verify-work`:** Full suite must be green
- **Max feedback latency:** ~10 seconds

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|-----------|-------------------|-------------|--------|
| 9-01-01 | 01 | 0 | IDENTITY-01 | unit | `pytest tests/test_identity_panel.py::test_generate_button_calls_generate_identity -x` | ❌ W0 | ⬜ pending |
| 9-01-02 | 01 | 0 | IDENTITY-01 | unit | `pytest tests/test_identity_panel.py::test_generation_failure_uses_status_not_error -x` | ❌ W0 | ⬜ pending |
| 9-01-03 | 01 | 0 | IDENTITY-02 | unit | `pytest tests/test_identity_panel.py::test_generation_success_enters_edit_mode -x` | ❌ W0 | ⬜ pending |
| 9-01-04 | 01 | 0 | IDENTITY-02 | unit | `pytest tests/test_identity_panel.py::test_first_time_approve_pins_identity -x` | ❌ W0 | ⬜ pending |
| 9-01-05 | 01 | 0 | DASH-04 | unit | `pytest tests/test_identity_panel.py::test_generate_button_disabled_when_no_docs -x` | ❌ W0 | ⬜ pending |
| 9-01-06 | 01 | 0 | DASH-04 | unit | `pytest tests/test_identity_panel.py::test_generate_button_enabled_when_docs_present -x` | ❌ W0 | ⬜ pending |
| 9-01-07 | 01 | 0 | DASH-04 | unit | `pytest tests/test_identity_panel.py::test_regen_diff_shown_in_expander -x` | ❌ W0 | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `tests/test_identity_panel.py` — 7 new test cases (file exists; append to existing 7 tests):
  - `test_generate_button_calls_generate_identity` — IDENTITY-01
  - `test_generation_failure_uses_status_not_error` — IDENTITY-01
  - `test_generation_success_enters_edit_mode` — IDENTITY-02
  - `test_first_time_approve_pins_identity` — IDENTITY-02
  - `test_generate_button_disabled_when_no_docs` — DASH-04
  - `test_generate_button_enabled_when_docs_present` — DASH-04
  - `test_regen_diff_shown_in_expander` — DASH-04

*Existing infrastructure covers all phase requirements — no new test file needed, just new test functions.*

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| st.status() spinner visually completes before edit mode appears | IDENTITY-01 | Streamlit rerun timing cannot be asserted in unit tests | Run app, click Generate, verify spinner shows "Identity generated" before edit form appears |
| Caption "AI-generated draft. Review all fields before pinning." visible in edit form | IDENTITY-02 | st.caption rendering not easily captured in mock-based tests | Run app, click Generate on success, verify caption at top of edit form |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 10s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
