# Phase 10: SSE Client Fault Tolerance - Context

**Gathered:** 2026-03-17
**Status:** Ready for planning

<domain>
## Phase Boundary

Fix `sse_client.py` so per-source fetch failures (status == "failed") are treated as non-fatal warnings, matching the backend pipeline's designed fault-tolerance behavior. The backend already handles per-source failures gracefully — the SSE client incorrectly aborts on them. No new capabilities added.

</domain>

<decisions>
## Implementation Decisions

### Core fix
- Change `sse_client.py:74` condition from `if stage == "error" or status == "failed":` to `if stage == "error":` only
- Per-source `status == "failed"` events update the stage log (✗ entry) but do NOT raise RuntimeError
- Only `stage == "error"` (terminal backend event) halts the stream with RuntimeError

### Incomplete stream handling
- Replace the silent `return {}` at end of `stream_analysis()` with `raise RuntimeError("Stream ended without a completion event")`
- Single generic error message — no need to distinguish server crash vs. clean disconnect (HTTP errors already raise via `response.raise_for_status()` before the loop)

### Warning UX
- Stage log only — the ✗ entries in the stage log are sufficient for per-source failure communication
- No `st.warning()` banner for degraded-mode runs (consistent with Phase 7 decision: failures appear inline in the log)
- No changes to main_area.py caller — if stream completes with "done", payload always has a full AnalysisResult (backend only emits "done" after generate_report() succeeds)

### Test strategy
- Unit tests only (mock `httpx.stream()` with fake SSE event sequences) — no integration test server needed
- New dedicated file: `tests/test_sse_client.py`
- Four required test scenarios:
  1. Partial failure completes — stream with 2 failed + 4 done fetch events; verifies analysis completes and returns payload
  2. All-sources-failed aborts — all 6 fetchers fail then `stage="error"` emitted; verifies RuntimeError raised
  3. Single stage='error' aborts — terminal error event raises RuntimeError; failed fetch stages do NOT trigger abort
  4. Stage log updates during stream — verifies `stage_log_placeholder.markdown()` called with correctly rendered log as events arrive

### Claude's Discretion
- Exact mock setup pattern for `httpx.stream()` (contextmanager mock vs. direct mock)
- Whether to use `unittest.mock` or `pytest-mock` for mocking

</decisions>

<code_context>
## Existing Code Insights

### Reusable Assets
- `src/business_generator/dashboard/sse_client.py`: `stream_analysis()` (the function under fix) and `_render_stage_log()` (already tested in `test_analysis_ui.py`)
- `src/business_generator/backend/pipeline_runner.py`: `_make_event()` helper — useful reference for constructing test SSE event JSON strings
- `tests/test_analysis_ui.py`: existing `_render_stage_log` tests show the established pattern for testing sse_client module functions

### Established Patterns
- Mock-based unit tests (no external services) — consistent with all other test files in this project
- `stage_log_placeholder` is a duck-typed object with `.markdown(str)` method — testable with `MagicMock()`
- SSE line format: `data: {json_string}\n` — test helpers must produce this exact format

### Integration Points
- `sse_client.py` is called from `main_area.py` (dashboard) — only `stream_analysis()` is the public interface; no changes to caller needed
- Backend `pipeline_runner.py:run_pipeline()` is the authoritative source for event schema — `stage`, `status`, `message`, `elapsed_s`, `payload` fields

</code_context>

<specifics>
## Specific Ideas

- The fix is a one-line change to `sse_client.py:74` — scope is minimal, test coverage is the main deliverable
- The incomplete-stream guard is a second small change to line 88 (return {} → raise RuntimeError)
- Both changes should be in a single atomic commit with the new test file

</specifics>

<deferred>
## Deferred Ideas

None — discussion stayed within phase scope.

</deferred>

---

*Phase: 10-sse-client-fault-tolerance*
*Context gathered: 2026-03-17*
