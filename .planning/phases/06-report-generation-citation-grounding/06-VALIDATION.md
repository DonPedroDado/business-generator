---
phase: 6
slug: report-generation-citation-grounding
status: draft
nyquist_compliant: false
wave_0_complete: false
created: 2026-03-15
---

# Phase 6 — Validation Strategy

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
| 6-01-01 | 01 | 1 | REPORT-01 | unit | `pytest tests/test_report_schema.py -x -q` | ❌ W0 | ⬜ pending |
| 6-01-02 | 01 | 1 | REPORT-01 | unit | `pytest tests/test_report_schema.py -x -q` | ❌ W0 | ⬜ pending |
| 6-02-01 | 02 | 1 | REPORT-02 | unit | `pytest tests/test_llm_prompt.py -x -q` | ❌ W0 | ⬜ pending |
| 6-02-02 | 02 | 1 | REPORT-02 | unit | `pytest tests/test_llm_prompt.py -x -q` | ❌ W0 | ⬜ pending |
| 6-03-01 | 03 | 2 | REPORT-03 | unit | `pytest tests/test_citation_verifier.py -x -q` | ❌ W0 | ⬜ pending |
| 6-03-02 | 03 | 2 | REPORT-03 | unit | `pytest tests/test_citation_verifier.py -x -q` | ❌ W0 | ⬜ pending |
| 6-04-01 | 04 | 2 | REPORT-04 | unit | `pytest tests/test_chart_generation.py -x -q` | ❌ W0 | ⬜ pending |
| 6-04-02 | 04 | 2 | REPORT-04 | unit | `pytest tests/test_chart_generation.py -x -q` | ❌ W0 | ⬜ pending |
| 6-05-01 | 05 | 3 | REPORT-01 | unit | `pytest tests/test_markdown_export.py -x -q` | ❌ W0 | ⬜ pending |
| 6-05-02 | 05 | 3 | REPORT-01 | integration | `pytest tests/test_markdown_export.py -x -q` | ❌ W0 | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `tests/test_report_schema.py` — stubs for REPORT-01 (AnalysisResult Pydantic schema)
- [ ] `tests/test_llm_prompt.py` — stubs for REPORT-02 (LLM prompt template)
- [ ] `tests/test_citation_verifier.py` — stubs for REPORT-03 (citation grounding verifier)
- [ ] `tests/test_chart_generation.py` — stubs for REPORT-04 (Plotly chart generation)
- [ ] `tests/test_markdown_export.py` — stubs for REPORT-01 (Markdown serialization)

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Collapsible source panel renders in UI | REPORT-01 | Requires browser/UI rendering | Open app, submit query, verify source panel toggle works |
| Plotly charts display correctly in frontend | REPORT-04 | Visual inspection required | Submit query with price data, verify chart renders with correct axes |
| Phantom citation rejection UX | REPORT-03 | End-to-end user flow | Craft prompt that produces hallucinated citation, verify rejection message shown |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 30s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
