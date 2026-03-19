---
phase: 11
slug: dashboard-ux-gap-closure
status: draft
nyquist_compliant: false
wave_0_complete: false
created: 2026-03-19
---

# Phase 11 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest |
| **Config file** | `pyproject.toml` `[tool.pytest.ini_options]` |
| **Quick run command** | `pytest tests/test_url_crawl_ui.py tests/test_run_analysis_guard.py -x` |
| **Full suite command** | `pytest tests/ -x` |
| **Estimated runtime** | ~5 seconds |

---

## Sampling Rate

- **After every task commit:** Run `pytest tests/test_url_crawl_ui.py tests/test_run_analysis_guard.py -x`
- **After every plan wave:** Run `pytest tests/ -x`
- **Before `/gsd:verify-work`:** Full suite must be green
- **Max feedback latency:** ~5 seconds

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|-----------|-------------------|-------------|--------|
| 11-01-01 | 01 | 0 | INGEST-04 | unit | `pytest tests/test_url_crawl_ui.py -x` | ❌ W0 | ⬜ pending |
| 11-01-02 | 01 | 0 | DASH-01 | unit | `pytest tests/test_run_analysis_guard.py -x` | ❌ W0 | ⬜ pending |
| 11-01-03 | 01 | 1 | INGEST-04 | unit | `pytest tests/test_url_crawl_ui.py -x` | ❌ W0 | ⬜ pending |
| 11-01-04 | 01 | 1 | DASH-01 | unit | `pytest tests/test_run_analysis_guard.py -x` | ❌ W0 | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `tests/test_url_crawl_ui.py` — 6 stubs for INGEST-04 URL crawl widget behaviors
- [ ] `tests/test_run_analysis_guard.py` — 3 stubs for DASH-01 Run Analysis guard behaviors

*No framework install needed — pytest already configured in pyproject.toml*

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Crawl button column layout renders compactly in sidebar | INGEST-04 | Visual layout; no Streamlit test runtime | Launch `python -m business_generator`, navigate to sidebar, verify URL input and Crawl button appear on same row |
| Disabled button tooltip "Pin a company identity first" shows on hover | DASH-01 | Tooltip hover requires browser interaction | Launch dashboard with no identity pinned, hover over Run Analysis, verify tooltip text |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 5s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
