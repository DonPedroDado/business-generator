---
phase: 7
slug: web-dashboard
status: draft
nyquist_compliant: false
wave_0_complete: false
created: 2026-03-15
---

# Phase 7 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest 7.x |
| **Config file** | pyproject.toml |
| **Quick run command** | `pytest tests/ -x -q` |
| **Full suite command** | `pytest tests/ -v` |
| **Estimated runtime** | ~30 seconds |

---

## Sampling Rate

- **After every task commit:** Run `pytest tests/ -x -q`
- **After every plan wave:** Run `pytest tests/ -v`
- **Before `/gsd:verify-work`:** Full suite must be green
- **Max feedback latency:** 30 seconds

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|-----------|-------------------|-------------|--------|
| 7-01-01 | 01 | 1 | DASH-01 | unit | `pytest tests/test_main_entry.py -x -q` | ❌ W0 | ⬜ pending |
| 7-01-02 | 01 | 1 | DASH-01 | integration | `pytest tests/test_api_server.py -x -q` | ❌ W0 | ⬜ pending |
| 7-02-01 | 02 | 2 | DASH-02 | manual | — | — | ⬜ pending |
| 7-02-02 | 02 | 2 | DASH-02 | unit | `pytest tests/test_upload_handler.py -x -q` | ❌ W0 | ⬜ pending |
| 7-03-01 | 03 | 2 | DASH-03 | manual | — | — | ⬜ pending |
| 7-03-02 | 03 | 2 | DASH-03 | unit | `pytest tests/test_identity_panel.py -x -q` | ❌ W0 | ⬜ pending |
| 7-04-01 | 04 | 2 | DASH-04 | manual | — | — | ⬜ pending |
| 7-04-02 | 04 | 2 | DASH-04 | unit | `pytest tests/test_analysis_ui.py -x -q` | ❌ W0 | ⬜ pending |
| 7-05-01 | 05 | 3 | DASH-05 | manual | — | — | ⬜ pending |
| 7-05-02 | 05 | 3 | DASH-05 | unit | `pytest tests/test_history_db.py -x -q` | ❌ W0 | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `tests/test_main_entry.py` — stubs for DASH-01 (single-command launch)
- [ ] `tests/test_api_server.py` — stubs for DASH-01 (FastAPI SSE backend)
- [ ] `tests/test_upload_handler.py` — stubs for DASH-02 (upload + progress)
- [ ] `tests/test_identity_panel.py` — stubs for DASH-03 (inline edit + re-pin)
- [ ] `tests/test_analysis_ui.py` — stubs for DASH-04 (blend slider + streaming)
- [ ] `tests/test_history_db.py` — stubs for DASH-05 (SQLite history schema)

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Drag-and-drop file upload UI | DASH-02 | Browser interaction, not automatable in pytest | Launch dashboard, drag a PDF onto the upload zone, verify per-file status indicator appears |
| Blend ratio slider live preview | DASH-04 | Streamlit widget interaction requires browser | Adjust slider, verify source distribution preview updates before submitting |
| Collapsible citation panel | DASH-05 | Streamlit UI interaction | Expand/collapse citation panel in rendered report, verify links are clickable |
| Identity inline edit + re-pin confirmation | DASH-03 | Streamlit session state interaction | Edit a field, confirm re-pin dialog appears, verify updated values persist |
| Plotly chart rendering in dashboard | DASH-05 | Visual validation | Submit an analysis query, verify charts render with correct axes and data |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 30s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
