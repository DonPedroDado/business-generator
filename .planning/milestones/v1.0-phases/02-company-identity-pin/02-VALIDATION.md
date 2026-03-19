---
phase: 2
slug: company-identity-pin
status: draft
nyquist_compliant: false
wave_0_complete: false
created: 2026-03-15
---

# Phase 2 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest |
| **Config file** | `pyproject.toml` — `[tool.pytest.ini_options]` with `asyncio_mode = "auto"`, `testpaths = ["tests"]` |
| **Quick run command** | `uv run pytest tests/test_identity_generator.py tests/test_identity_store.py tests/test_identity_injector.py -x` |
| **Full suite command** | `uv run pytest tests/ -x` |
| **Estimated runtime** | ~5 seconds |

---

## Sampling Rate

- **After every task commit:** Run `uv run pytest tests/test_identity_generator.py tests/test_identity_store.py tests/test_identity_injector.py -x`
- **After every plan wave:** Run `uv run pytest tests/ -x`
- **Before `/gsd:verify-work`:** Full suite must be green
- **Max feedback latency:** ~5 seconds

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|-----------|-------------------|-------------|--------|
| 2-01-01 | 01 | 1 | IDENTITY-01 | unit | `uv run pytest tests/test_identity_generator.py::test_generate_success -x` | ❌ Wave 0 | ⬜ pending |
| 2-01-02 | 01 | 1 | IDENTITY-01 | unit | `uv run pytest tests/test_identity_generator.py::test_generate_llm_failure -x` | ❌ Wave 0 | ⬜ pending |
| 2-01-03 | 01 | 1 | IDENTITY-01 | unit | `uv run pytest tests/test_identity_generator.py::test_generate_no_documents -x` | ❌ Wave 0 | ⬜ pending |
| 2-01-04 | 01 | 1 | IDENTITY-01 | unit | `uv run pytest tests/test_identity_generator.py::test_generate_invalid_json -x` | ❌ Wave 0 | ⬜ pending |
| 2-02-01 | 02 | 1 | IDENTITY-02 | unit | `uv run pytest tests/test_identity_store.py::test_approve_increments_version -x` | ❌ Wave 0 | ⬜ pending |
| 2-02-02 | 02 | 1 | IDENTITY-02 | unit | `uv run pytest tests/test_identity_store.py::test_version_pruning -x` | ❌ Wave 0 | ⬜ pending |
| 2-02-03 | 02 | 1 | IDENTITY-02 | unit | `uv run pytest tests/test_identity_store.py::test_diff_shows_changes -x` | ❌ Wave 0 | ⬜ pending |
| 2-02-04 | 02 | 1 | IDENTITY-02 | unit | `uv run pytest tests/test_identity_store.py::test_revert -x` | ❌ Wave 0 | ⬜ pending |
| 2-03-01 | 03 | 2 | IDENTITY-03 | unit | `uv run pytest tests/test_identity_injector.py::test_inject_prepends_system_message -x` | ❌ Wave 0 | ⬜ pending |
| 2-03-02 | 03 | 2 | IDENTITY-03 | unit | `uv run pytest tests/test_identity_injector.py::test_inject_raises_without_approved -x` | ❌ Wave 0 | ⬜ pending |
| 2-03-03 | 03 | 2 | IDENTITY-03 | unit | `uv run pytest tests/test_identity_injector.py::test_render_prose_format -x` | ❌ Wave 0 | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `tests/test_identity_generator.py` — stubs for IDENTITY-01 (4 test functions: test_generate_success, test_generate_llm_failure, test_generate_no_documents, test_generate_invalid_json)
- [ ] `tests/test_identity_store.py` — stubs for IDENTITY-02 (4 test functions: test_approve_increments_version, test_version_pruning, test_diff_shows_changes, test_revert)
- [ ] `tests/test_identity_injector.py` — stubs for IDENTITY-03 (3 test functions: test_inject_prepends_system_message, test_inject_raises_without_approved, test_render_prose_format)
- [ ] `tests/conftest.py` additions — `tmp_identity_db` fixture (patches `_conn` singleton + uses `tmp_path`), `mock_llm_response` helper, `populated_chroma` fixture (in-memory collection with sample chunks)

*No new framework install needed — pytest, pytest-asyncio already in `[project.optional-dependencies.dev]`*

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Source chunk traceability display | IDENTITY-02 | UI concern — requires visual inspection of which chunks informed each field | After generating identity, verify each field shows source chunk references in the returned metadata |
| Diff display between old and new identity | IDENTITY-02 | Output formatting — requires human review of diff readability | Generate identity, approve, regenerate, verify diff is readable before approving new version |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 5s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
