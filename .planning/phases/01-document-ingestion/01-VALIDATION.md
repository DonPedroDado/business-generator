---
phase: 1
slug: document-ingestion
status: draft
nyquist_compliant: false
wave_0_complete: false
created: 2026-03-14
---

# Phase 1 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest (latest) + pytest-asyncio (for crawl4ai async tests) |
| **Config file** | `pyproject.toml` `[tool.pytest.ini_options]` — Wave 0 installs |
| **Quick run command** | `pytest tests/ -x -q` |
| **Full suite command** | `pytest tests/ -v --tb=short` |
| **Estimated runtime** | ~30 seconds |

---

## Sampling Rate

- **After every task commit:** Run `pytest tests/ -x -q`
- **After every plan wave:** Run `pytest tests/ -v --tb=short`
- **Before `/gsd:verify-work`:** Full suite must be green
- **Max feedback latency:** 30 seconds

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|-----------|-------------------|-------------|--------|
| 01-01-scaffold | 01-01 | 0 | all | infra | `pytest tests/ -x -q` | ❌ W0 | ⬜ pending |
| 01-02-pdf-digital | 01-02 | 1 | INGEST-01 | unit | `pytest tests/test_pdf.py::test_digital_pdf_ingestion -x` | ❌ W0 | ⬜ pending |
| 01-02-pdf-scanned | 01-02 | 1 | INGEST-01 | unit | `pytest tests/test_pdf.py::test_scanned_pdf_detection -x` | ❌ W0 | ⬜ pending |
| 01-02-pdf-partial | 01-02 | 1 | INGEST-01 | unit | `pytest tests/test_pdf.py::test_partial_pdf_warnings -x` | ❌ W0 | ⬜ pending |
| 01-03-xlsx | 01-03 | 2 | INGEST-02 | unit | `pytest tests/test_spreadsheet.py::test_xlsx_header_prepend -x` | ❌ W0 | ⬜ pending |
| 01-03-csv | 01-03 | 2 | INGEST-02 | unit | `pytest tests/test_spreadsheet.py::test_csv_row_chunking -x` | ❌ W0 | ⬜ pending |
| 01-03-docx | 01-03 | 2 | INGEST-03 | unit | `pytest tests/test_docx.py::test_docx_paragraphs_and_tables -x` | ❌ W0 | ⬜ pending |
| 01-04-web-crawl | 01-04 | 3 | INGEST-04 | integration | `pytest tests/test_web.py::test_bfs_depth_and_domain -x` | ❌ W0 | ⬜ pending |
| 01-04-web-sparse | 01-04 | 3 | INGEST-04 | unit | `pytest tests/test_web.py::test_sparse_page_warning -x` | ❌ W0 | ⬜ pending |
| 01-05-list | 01-05 | 4 | INGEST-05 | unit | `pytest tests/test_store.py::test_list_documents -x` | ❌ W0 | ⬜ pending |
| 01-05-delete | 01-05 | 4 | INGEST-05 | unit | `pytest tests/test_store.py::test_delete_document -x` | ❌ W0 | ⬜ pending |
| 01-xx-duplicate | all | 1 | cross-cutting | unit | `pytest tests/test_store.py::test_duplicate_replace -x` | ❌ W0 | ⬜ pending |
| 01-xx-quality-gate | all | 1 | cross-cutting | unit | `pytest tests/test_chunker.py::test_quality_gate -x` | ❌ W0 | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `tests/conftest.py` — shared fixtures: `tmp_chroma_client`, sample PDF/XLSX/DOCX/CSV fixture files
- [ ] `tests/test_pdf.py` — stubs for INGEST-01 (digital PDF, scanned PDF, partial parse)
- [ ] `tests/test_spreadsheet.py` — stubs for INGEST-02 (XLSX header-prepend, CSV row chunking)
- [ ] `tests/test_docx.py` — stubs for INGEST-03 (paragraphs and tables)
- [ ] `tests/test_web.py` — stubs for INGEST-04 (BFS depth/domain, sparse page warning)
- [ ] `tests/test_store.py` — stubs for INGEST-05 + duplicate handling
- [ ] `tests/test_chunker.py` — stubs for quality gate logic
- [ ] `uv add --dev pytest pytest-asyncio` — framework install
- [ ] `playwright install chromium` — required for crawl4ai import even on static HTTP path

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| User receives clear success/failure feedback in the UI | INGEST-01 | UI feedback requires visual inspection | Upload a PDF via CLI/UI; confirm success message includes chunk count and any warnings |
| User can view the document list and see all ingested documents | INGEST-05 | List display is a UI/CLI output concern | Ingest 2-3 documents; run list command; verify all appear with filename, type, date |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 30s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
