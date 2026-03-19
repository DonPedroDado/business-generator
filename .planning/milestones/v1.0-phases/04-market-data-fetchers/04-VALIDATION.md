---
phase: 4
slug: market-data-fetchers
status: draft
nyquist_compliant: false
wave_0_complete: false
created: 2026-03-15
---

# Phase 4 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest + pytest-asyncio (asyncio_mode = "auto") |
| **Config file** | `pyproject.toml` — `[tool.pytest.ini_options]` |
| **Quick run command** | `pytest tests/test_fetchers.py -x -q` |
| **Full suite command** | `pytest tests/ -q` |
| **Estimated runtime** | ~15 seconds (unit only, mocked) |

---

## Sampling Rate

- **After every task commit:** Run `pytest tests/test_fetchers.py -x -q`
- **After every plan wave:** Run `pytest tests/ -q`
- **Before `/gsd:verify-work`:** Full suite must be green
- **Max feedback latency:** ~15 seconds

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|-----------|-------------------|-------------|--------|
| 04-01-xx | 04-01 | 1 | SIGNAL-01..06 | unit | `pytest tests/test_fetchers.py::test_cache_hit -x` | ❌ W0 | ⬜ pending |
| 04-01-xx | 04-01 | 1 | SIGNAL-01..06 | unit | `pytest tests/test_fetchers.py::test_fetch_all_partial_failure -x` | ❌ W0 | ⬜ pending |
| 04-02-xx | 04-02 | 2 | SIGNAL-01 | unit (mock) | `pytest tests/test_fetchers.py::test_news_fetcher -x` | ❌ W0 | ⬜ pending |
| 04-02-xx | 04-02 | 2 | SIGNAL-01 | integration | `pytest tests/test_fetchers.py -m integration -k news` | ❌ W0 | ⬜ pending |
| 04-02-xx | 04-02 | 2 | SIGNAL-05 | unit (mock httpx) | `pytest tests/test_fetchers.py::test_rss_fetcher -x` | ❌ W0 | ⬜ pending |
| 04-03-xx | 04-03 | 2 | SIGNAL-02 | unit (mock to_thread) | `pytest tests/test_fetchers.py::test_stock_fetcher -x` | ❌ W0 | ⬜ pending |
| 04-03-xx | 04-03 | 2 | SIGNAL-04 | unit (mock Company) | `pytest tests/test_fetchers.py::test_edgar_fetcher -x` | ❌ W0 | ⬜ pending |
| 04-04-xx | 04-04 | 2 | SIGNAL-03 | unit (mock asyncpraw) | `pytest tests/test_fetchers.py::test_reddit_fetcher -x` | ❌ W0 | ⬜ pending |
| 04-05-xx | 04-05 | 2 | SIGNAL-06 | unit (mock timeout) | `pytest tests/test_fetchers.py::test_trends_fetcher_degradation -x` | ❌ W0 | ⬜ pending |
| 04-06-xx | 04-06 | 3 | SIGNAL-01..06 | integration (local ChromaDB) | `pytest tests/test_fetchers.py -m integration -k ingestion` | ❌ W0 | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `tests/test_fetchers.py` — unit + integration stubs for SIGNAL-01 through SIGNAL-06
- [ ] `tests/conftest.py` — extend with: mock Reddit instance, mock NewsApiClient, sample RSS XML fixture, mock edgartools Company

*Existing `tests/conftest.py` likely has ChromaDB fixtures from Phase 1 — extend rather than replace.*

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| asyncpraw confirmed NOT called from Streamlit process | SIGNAL-03 | Import path verification requires code review | Grep for asyncpraw imports in `src/business_generator/streamlit/` or any `st.*` callback — must be zero matches |
| trendspyg API surface matches source code | SIGNAL-06 | LOW-confidence finding from research | Read trendspyg source in plan 04-05 and confirm actual method interface before writing fetcher |
| edgartools `.text` / `.items` accessor for 10-K narrative | SIGNAL-04 | MEDIUM-confidence finding | Test against real TenK object in plan 04-03 before implementing EdgarFetcher |
| Source-status table appears in every report header | SIGNAL-06 | UI/output format | Run end-to-end with one source forced to fail; verify table shows failed/partial/success per source |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 15s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
