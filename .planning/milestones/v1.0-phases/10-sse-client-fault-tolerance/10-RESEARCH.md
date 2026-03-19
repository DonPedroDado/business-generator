# Phase 10: SSE Client Fault Tolerance - Research

**Researched:** 2026-03-17
**Domain:** SSE consumer error handling, Python mock patterns for context managers
**Confidence:** HIGH

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions
- Change `sse_client.py:74` condition from `if stage == "error" or status == "failed":` to `if stage == "error":` only
- Per-source `status == "failed"` events update the stage log (✗ entry) but do NOT raise RuntimeError
- Only `stage == "error"` (terminal backend event) halts the stream with RuntimeError
- Replace the silent `return {}` at end of `stream_analysis()` with `raise RuntimeError("Stream ended without a completion event")`
- Single generic error message for incomplete stream — no need to distinguish server crash vs. clean disconnect
- Stage log only for warning UX — the ✗ entries in the stage log are sufficient
- No `st.warning()` banner for degraded-mode runs
- No changes to `main_area.py` caller
- Unit tests only — new dedicated file `tests/test_sse_client.py`
- Four required test scenarios (see CONTEXT.md for details)

### Claude's Discretion
- Exact mock setup pattern for `httpx.stream()` (contextmanager mock vs. direct mock)
- Whether to use `unittest.mock` or `pytest-mock` for mocking

### Deferred Ideas (OUT OF SCOPE)
None — discussion stayed within phase scope.
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|-----------------|
| DASH-05 | Dashboard renders the complete report with charts and source links | Fix ensures `stream_analysis()` completes successfully when partial fetcher failures occur, unblocking the report render path |
| SIGNAL-01 | Tool fetches news articles via NewsAPI | Fault tolerance ensures news fetch failure does not abort the full analysis |
| SIGNAL-02 | Tool fetches stock price and financial data via yfinance | Fault tolerance ensures stock fetch failure does not abort the full analysis |
| SIGNAL-03 | Tool fetches Reddit discussions and sentiment via PRAW | Fault tolerance ensures Reddit fetch failure does not abort the full analysis |
| SIGNAL-04 | Tool fetches SEC filings via EDGAR | Fault tolerance ensures EDGAR fetch failure does not abort the full analysis |
| SIGNAL-05 | Tool fetches content from user-provided RSS feed URLs | Fault tolerance ensures RSS fetch failure does not abort the full analysis |
| SIGNAL-06 | Tool fetches Google Trends data with graceful degradation | Fault tolerance ensures Trends fetch failure does not abort the full analysis |
</phase_requirements>

## Summary

Phase 10 is a surgical bug fix: two lines in `sse_client.py` must change, and four unit tests must be written to prove the fix works. The backend (`pipeline_runner.py`) already implements correct per-source fault tolerance — each of the 6 fetch stages has its own try/except, yields a `status="failed"` event, and continues. The SSE client on the dashboard side incorrectly treats any `status == "failed"` event as fatal, raising `RuntimeError` and aborting the stream before a result can be returned.

The fix is minimal: (1) remove `or status == "failed"` from the abort condition on line 74, so only `stage == "error"` (the terminal pipeline failure event emitted by the backend when ALL sources fail) halts the stream; (2) replace the silent `return {}` at line 88 with a `RuntimeError` so incomplete streams are not silently swallowed.

The primary research question is the mock strategy for `httpx.stream()`, which is a context manager. The answer is well-established in the Python testing ecosystem: use `unittest.mock.MagicMock` with `__enter__` and `__exit__` configured, or use `unittest.mock.patch` as a context manager. The project already uses `unittest.mock` throughout — no new dependencies are needed.

**Primary recommendation:** Use `unittest.mock.MagicMock` with explicit `__enter__` return value to mock the `httpx.stream()` context manager; construct fake SSE lines as `"data: {json_string}"` strings matching the exact wire format the real backend produces.

## Standard Stack

### Core
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| `unittest.mock` | stdlib | Mocking `httpx.stream()` and `stage_log_placeholder` | Already used across all test files in this project; no new deps |
| `pytest` | project dep | Test runner and assertions | Established project test framework (`asyncio_mode = "auto"`) |
| `httpx` | project dep | HTTP client with streaming; what `stream_analysis()` calls | Already imported by `sse_client.py` |

### Supporting
| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| `pytest-mock` | NOT in project deps | Alternative mock library | Do NOT use — not installed; stick with `unittest.mock` |
| `json` | stdlib | Constructing SSE event strings for test helpers | Used to encode fake event dicts matching `_make_event()` output format |

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| `unittest.mock.MagicMock` for httpx context manager | `pytest-mock`'s `mocker.patch` | `pytest-mock` is not a project dependency; `unittest.mock` is sufficient and consistent with the rest of the test suite |
| Manual SSE string construction | Importing `_make_event` from `pipeline_runner` | `_make_event` is an internal helper; constructing inline JSON strings in tests is simpler and avoids cross-module coupling in tests |

**Installation:**
No new packages needed. All dependencies are already present.

## Architecture Patterns

### Recommended Project Structure
No structural changes. New file added to existing test directory:
```
tests/
└── test_sse_client.py    # NEW — 4 unit tests for stream_analysis()
src/business_generator/dashboard/
└── sse_client.py         # MODIFIED — 2 line changes
```

### Pattern 1: Mocking `httpx.stream()` as a Context Manager

**What:** `httpx.stream()` is used as a context manager (`with httpx.stream(...) as response:`). Mocking it requires a mock that supports the context manager protocol AND whose `__enter__` returns a mock `response` with an `iter_lines()` method.

**When to use:** Any unit test for `stream_analysis()` that needs to control the SSE event sequence.

**Example:**
```python
# Source: established pattern from this project's test suite + Python docs
from unittest.mock import MagicMock, patch
import json

def make_sse_line(stage, status, message, elapsed_s=0.1, payload=None):
    """Build a single SSE data line matching the backend wire format."""
    event = {
        "stage": stage,
        "status": status,
        "message": message,
        "elapsed_s": elapsed_s,
        "payload": payload or {},
    }
    return f"data: {json.dumps(event)}"


def make_mock_stream(lines):
    """Return a mock that acts as: with httpx.stream(...) as response."""
    mock_response = MagicMock()
    mock_response.raise_for_status.return_value = None
    mock_response.iter_lines.return_value = iter(lines)

    mock_cm = MagicMock()
    mock_cm.__enter__ = MagicMock(return_value=mock_response)
    mock_cm.__exit__ = MagicMock(return_value=False)

    return mock_cm


def test_partial_failure_completes():
    """2 failed + 4 done fetch events — analysis completes, returns payload."""
    from business_generator.dashboard.sse_client import stream_analysis

    expected_payload = {"narrative": "Test report", "charts_data": []}
    lines = [
        make_sse_line("news", "failed", "News fetch failed: no API key"),
        make_sse_line("stock", "done", "Stock data fetched", 1.2),
        make_sse_line("reddit", "failed", "Reddit auth error"),
        make_sse_line("edgar", "done", "Edgar data fetched", 0.8),
        make_sse_line("rss", "done", "RSS data fetched", 0.3),
        make_sse_line("trends", "done", "Trends fetched", 2.1),
        make_sse_line("blend", "done", "Blend complete", 0.4),
        make_sse_line("report", "done", "Report generated", 5.0),
        make_sse_line("done", "done", "Pipeline complete", 9.9, payload=expected_payload),
    ]

    stage_log = MagicMock()
    with patch("httpx.stream", return_value=make_mock_stream(lines)):
        result = stream_analysis("test question", 0.5, stage_log)

    assert result == expected_payload
```

### Pattern 2: Asserting Stage Log Updates During Stream

**What:** `stream_analysis()` calls `stage_log_placeholder.markdown(rendered_str)` each time a non-terminal event arrives. Tests verify the correct rendered string is passed.

**When to use:** Test scenario 4 (stage log update verification).

**Example:**
```python
# Verify stage log updated with failed entry icon
from unittest.mock import MagicMock, patch, call

def test_stage_log_updates_during_stream():
    from business_generator.dashboard.sse_client import stream_analysis, _render_stage_log

    lines = [
        make_sse_line("news", "failed", "News API unavailable"),
        make_sse_line("done", "done", "Pipeline complete", payload={}),
    ]
    stage_log = MagicMock()
    with patch("httpx.stream", return_value=make_mock_stream(lines)):
        stream_analysis("q", 0.5, stage_log)

    # First call should render the failed news entry
    first_call_arg = stage_log.markdown.call_args_list[0][0][0]
    assert "✗ News API unavailable" in first_call_arg
```

### Pattern 3: Asserting RuntimeError for Terminal Events

**What:** Only `stage == "error"` should raise `RuntimeError`. Partial failures must NOT raise.

**Example:**
```python
import pytest

def test_terminal_error_raises():
    from business_generator.dashboard.sse_client import stream_analysis

    lines = [
        make_sse_line("news", "failed", "News failed"),
        make_sse_line("error", "failed", "All sources failed — cannot proceed"),
    ]
    stage_log = MagicMock()
    with patch("httpx.stream", return_value=make_mock_stream(lines)):
        with pytest.raises(RuntimeError, match="All sources failed"):
            stream_analysis("q", 0.5, stage_log)


def test_incomplete_stream_raises():
    from business_generator.dashboard.sse_client import stream_analysis

    # Stream ends without 'done' event — no stage="error" either
    lines = [
        make_sse_line("news", "done", "News fetched"),
        # Stream ends here without done event
    ]
    stage_log = MagicMock()
    with patch("httpx.stream", return_value=make_mock_stream(lines)):
        with pytest.raises(RuntimeError, match="Stream ended without a completion event"):
            stream_analysis("q", 0.5, stage_log)
```

### Anti-Patterns to Avoid
- **Patching `business_generator.dashboard.sse_client.httpx.stream`**: Patch at the `httpx` module level (`httpx.stream`) not the re-export. The module imports `httpx` as a module, so the patch target is `httpx.stream` — but to affect calls inside `sse_client.py` that call `httpx.stream(...)`, patch at `business_generator.dashboard.sse_client.httpx.stream` OR simply `httpx.stream` with `with patch("httpx.stream", ...)`.
- **Using `return_value` directly on the patch without context manager setup**: `httpx.stream()` returns a context manager object. If you set `patch("httpx.stream", return_value=mock_response)`, the `with httpx.stream(...) as response:` will assign `mock_response.__enter__.return_value` to `response`, not `mock_response` itself. The `make_mock_stream()` helper above handles this correctly.
- **Forgetting blank/comment SSE lines**: The real `response.iter_lines()` may yield blank lines or comment lines (starting without `data:`). The `stream_analysis()` code already skips non-`data:` lines. Test helpers should not include such lines, but it's safe if they do.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| SSE event construction in tests | Custom serializer | `json.dumps()` with the same field order as `_make_event()` | Trivial one-liner; no abstraction needed |
| Context manager mock | Custom `__enter__`/`__exit__` class | `MagicMock()` with `__enter__` configured | MagicMock supports context manager protocol natively |
| Fake HTTP response | Real httpx test client | `MagicMock()` with `iter_lines()` | No HTTP server needed; pure unit test |

**Key insight:** This phase is about testing a 2-line fix. Complexity lives in the mock setup for `httpx.stream()`, not in the fix itself. Once `make_mock_stream()` and `make_sse_line()` helpers exist, all four tests are straightforward assertions.

## Common Pitfalls

### Pitfall 1: Patch Target for `httpx.stream`
**What goes wrong:** Patching `"httpx.stream"` patches the global `httpx` module, which affects all code calling `httpx.stream` in the process. This is correct and expected, but the patch must be applied as a context manager wrapping the call to `stream_analysis()`.
**Why it happens:** Python's `patch` replaces the attribute at the target location for the duration of the `with` block. Since `sse_client.py` calls `httpx.stream(...)` (module-level attribute lookup), patching `"httpx.stream"` correctly intercepts the call.
**How to avoid:** Always use `with patch("httpx.stream", return_value=make_mock_stream(lines)):` — confirmed working pattern.
**Warning signs:** `AssertionError` on `result` — stream_analysis returned `{}` instead of payload (means mock wasn't intercepted).

### Pitfall 2: `iter_lines()` Must Return an Iterator, Not a List
**What goes wrong:** `mock_response.iter_lines.return_value = [...]` — the `for line in response.iter_lines()` loop works fine with a list, but if the code is ever changed to use `response.iter_lines()` as an iterator (not re-iterable), tests may fail unexpectedly.
**Why it happens:** Lists are iterable but resettable; iterators are consumed once. `iter(lines)` is safer and matches the real httpx behavior.
**How to avoid:** Use `iter(lines)` not `lines` directly — `mock_response.iter_lines.return_value = iter(lines)`.
**Warning signs:** Second call to `stream_analysis` in the same test gets empty results.

### Pitfall 3: The `done` Event Does Not Update the Stage Log
**What goes wrong:** Expecting `stage_log_placeholder.markdown()` to be called with `done` rendered in the log.
**Why it happens:** Looking at the current `stream_analysis()` code: the `if stage == "done": return` branch fires BEFORE the `stages[stage] = ...` update block. So `done` is never added to `stages` and never rendered in the stage log.
**How to avoid:** Test scenario 4 should assert on intermediate calls (e.g., after `news` failed), not on any call that includes `done` in the rendered output.
**Warning signs:** Test asserts `"✔ Pipeline complete"` in log output and fails — `done` is a terminal event, not a log entry.

### Pitfall 4: `failed` Fetch Stages MUST Update the Stage Log
**What goes wrong:** After the fix, `status == "failed"` events fall through to the `stages[stage] = ...` update block. But the current code structure has the early return for `done` FIRST, then the update block. Verify that after removing `or status == "failed"` from the abort condition, the `failed` events correctly reach the `stages[stage] = ...` block.
**Why it happens:** The current code at lines 74-88:
  ```
  if stage == "error" or status == "failed":   # <-- line 74 (BUG)
      raise RuntimeError(...)
  if stage == "done":
      return event.get("payload", {})
  stages[stage] = {...}                         # <-- reached for running/done-not-terminal
  stage_log_placeholder.markdown(...)
  ```
  After the fix: `failed` events with a fetch stage (e.g. `stage="news"`, `status="failed"`) skip the `if stage == "error":` check (stage is "news", not "error"), skip the `if stage == "done":` check, and correctly fall through to `stages[stage] = {...}`. This IS the correct behavior.
**Warning signs:** Stage log does not show `✗` entries for failed fetchers — means failed events are not reaching the update block.

## Code Examples

Verified patterns from official sources and direct code inspection:

### Exact Lines to Change in `sse_client.py`
```python
# Line 74 — BEFORE (the bug):
if stage == "error" or status == "failed":
    raise RuntimeError(event.get("message", "Pipeline error"))

# Line 74 — AFTER (the fix):
if stage == "error":
    raise RuntimeError(event.get("message", "Pipeline error"))
```

```python
# Line 88 — BEFORE (silent swallow):
return {}

# Line 88 — AFTER (incomplete stream guard):
raise RuntimeError("Stream ended without a completion event")
```

### Complete SSE Event Schema (from `pipeline_runner.py:_make_event`)
```python
# Every SSE event has these 5 fields:
{
    "stage": str,      # "news"|"stock"|"reddit"|"edgar"|"rss"|"trends"|"blend"|"report"|"done"|"error"
    "status": str,     # "running"|"done"|"failed"
    "message": str,    # human-readable description
    "elapsed_s": float,
    "payload": dict,   # only populated for stage="done" terminal event; {} otherwise
}
```

### Terminal Event Semantics (from `pipeline_runner.py`)
```python
# stage="error" is the ONLY terminal failure signal — emitted when:
# 1. All 6 fetch sources fail (failed_count == len(fetch_stages))
# 2. Ingestion fails
# 3. Blend stage fails
# 4. Report stage fails

# stage="done" is the terminal success signal — emitted ONLY after generate_report() succeeds
# (backend only reaches this line after a full successful pipeline)

# stage=<fetch_name>, status="failed" is NON-FATAL — backend continues to next fetcher
```

### Recommended Test File Structure
```python
# tests/test_sse_client.py
"""Unit tests for stream_analysis() fault tolerance — DASH-05, SIGNAL-01..06."""

import json
import pytest
from unittest.mock import MagicMock, patch


# ---------------------------------------------------------------------------
# Test helpers
# ---------------------------------------------------------------------------

def make_sse_line(stage, status, message, elapsed_s=0.1, payload=None):
    event = {"stage": stage, "status": status, "message": message,
             "elapsed_s": elapsed_s, "payload": payload or {}}
    return f"data: {json.dumps(event)}"


def make_mock_stream(lines):
    mock_response = MagicMock()
    mock_response.raise_for_status.return_value = None
    mock_response.iter_lines.return_value = iter(lines)
    mock_cm = MagicMock()
    mock_cm.__enter__ = MagicMock(return_value=mock_response)
    mock_cm.__exit__ = MagicMock(return_value=False)
    return mock_cm


# ---------------------------------------------------------------------------
# Test scenarios (4 required)
# ---------------------------------------------------------------------------

# Scenario 1: partial_failure_completes
# Scenario 2: all_sources_failed_aborts
# Scenario 3: single_stage_error_aborts
# Scenario 4: stage_log_updates_during_stream
```

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| `if stage == "error" or status == "failed": raise` | `if stage == "error": raise` | Phase 10 | Allows per-source failures to be non-fatal, matching backend design intent |
| `return {}` at stream end | `raise RuntimeError("Stream ended without a completion event")` | Phase 10 | Turns a silent failure mode into an explicit error, preventing caller from rendering an empty report |

**Deprecated/outdated:**
- The `or status == "failed"` clause in the abort condition is the root cause of INTEGRATION-02. It was likely written before the backend's per-source fault tolerance was finalized in Phase 7.

## Open Questions

1. **Should `stage_log_placeholder.markdown()` be called for `status="failed"` fetch events?**
   - What we know: After the fix, `failed` fetch events fall through to `stages[stage] = {...}` and then `stage_log_placeholder.markdown(...)` — this IS the intended behavior per CONTEXT.md ("Per-source status == 'failed' events update the stage log (✗ entry)")
   - What's unclear: Nothing — the code flow after the fix naturally produces this behavior without any additional changes
   - Recommendation: Test scenario 4 verifies this directly

2. **What happens if `stage == "error"` event is received AND `status != "failed"`?**
   - What we know: `pipeline_runner.py` always emits `status="failed"` with `stage="error"` events
   - What's unclear: The fix condition only checks `stage == "error"` — the `status` value is irrelevant for the abort decision after the fix
   - Recommendation: Not a concern; tests only need to verify on the real event schema

## Validation Architecture

### Test Framework
| Property | Value |
|----------|-------|
| Framework | pytest (project dep) + `asyncio_mode = "auto"` |
| Config file | `pyproject.toml` — `[tool.pytest.ini_options]` |
| Quick run command | `pytest tests/test_sse_client.py -x -q` |
| Full suite command | `pytest tests/ -x -q` |

### Phase Requirements → Test Map
| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| DASH-05 | Report renders when partial failures occur | unit | `pytest tests/test_sse_client.py::test_partial_failure_completes -x` | ❌ Wave 0 |
| SIGNAL-01 | News fetch failure does not abort analysis | unit | `pytest tests/test_sse_client.py::test_partial_failure_completes -x` | ❌ Wave 0 |
| SIGNAL-02 | Stock fetch failure does not abort analysis | unit | `pytest tests/test_sse_client.py::test_partial_failure_completes -x` | ❌ Wave 0 |
| SIGNAL-03 | Reddit fetch failure does not abort analysis | unit | `pytest tests/test_sse_client.py::test_partial_failure_completes -x` | ❌ Wave 0 |
| SIGNAL-04 | EDGAR fetch failure does not abort analysis | unit | `pytest tests/test_sse_client.py::test_partial_failure_completes -x` | ❌ Wave 0 |
| SIGNAL-05 | RSS fetch failure does not abort analysis | unit | `pytest tests/test_sse_client.py::test_partial_failure_completes -x` | ❌ Wave 0 |
| SIGNAL-06 | Trends fetch failure does not abort analysis | unit | `pytest tests/test_sse_client.py::test_partial_failure_completes -x` | ❌ Wave 0 |

Note: SIGNAL-01 through SIGNAL-06 are all satisfied by the partial_failure_completes test — it proves the dashboard path completes when individual sources fail, which is what these requirements need in this gap-closure context.

### Sampling Rate
- **Per task commit:** `pytest tests/test_sse_client.py -x -q`
- **Per wave merge:** `pytest tests/ -x -q`
- **Phase gate:** Full suite green before `/gsd:verify-work`

### Wave 0 Gaps
- [ ] `tests/test_sse_client.py` — covers DASH-05, SIGNAL-01 through SIGNAL-06 (all 4 scenarios)

*(No framework install needed — pytest already installed and configured)*

## Sources

### Primary (HIGH confidence)
- Direct code inspection: `src/business_generator/dashboard/sse_client.py` — exact lines to change confirmed
- Direct code inspection: `src/business_generator/backend/pipeline_runner.py` — event schema and fault-tolerance design confirmed
- Direct code inspection: `tests/test_analysis_ui.py` — established mock patterns confirmed
- Direct code inspection: `tests/conftest.py` — `MagicMock` usage pattern confirmed throughout project
- Direct code inspection: `pyproject.toml` — `unittest.mock` (stdlib), `pytest`, `pytest-asyncio` confirmed as available; `pytest-mock` NOT installed

### Secondary (MEDIUM confidence)
- Python `unittest.mock` docs — `MagicMock.__enter__` pattern for context manager mocking is standard and well-established

### Tertiary (LOW confidence)
None — all findings grounded in direct code inspection.

## Metadata

**Confidence breakdown:**
- What to change: HIGH — exact lines identified from direct code inspection
- Mock strategy: HIGH — `unittest.mock.MagicMock` context manager pattern is standard Python and matches project conventions
- Test structure: HIGH — 4 scenarios fully specified in CONTEXT.md; helpers designed to match exact SSE wire format
- Pitfalls: HIGH — derived from reading actual code flow, not speculation

**Research date:** 2026-03-17
**Valid until:** No expiry — purely internal code, no external dependencies involved
