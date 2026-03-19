# Phase 11: Dashboard UX Gap Closure - Research

**Researched:** 2026-03-19
**Domain:** Streamlit dashboard UI — sidebar widget additions and conditional button logic
**Confidence:** HIGH

---

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions

**URL input placement:**
- Lives in `render_docs_section()` below the file uploader and above the Indexed Documents list
- `st.subheader("Crawl a URL")` label — matches the "Indexed Documents" subheader visual rhythm
- URL text input + Crawl button on the same row using col layout (~80% input / ~20% button) — matches the doc list col1/col2 pattern, compact in sidebar

**Crawl feedback UX:**
- `st.status("Crawling URL...")` while in progress — mirrors "Processing {filename}..." pattern
- On success: `status.update(label="✔ {result.chunks_stored} chunks indexed", state="complete")` — same pattern as file upload success
- On failure: `status.update(label="✗ {_translate_error(result.error)}", state="error")` — reuse existing error translator
- URL input clears after successful crawl — session state key reset on success
- Crawl button disables during crawl — `url_crawling` session state flag (same pattern as `identity_generating` in Phase 9)

**Run Analysis guard:**
- Disabled button + tooltip only — no additional `st.info()` banner
- Two separate conditions OR'd: `submit_disabled = analysis_running OR (get_active() is None)`
- Tooltip text: `"Pin a company identity first"` (shown when identity is None; not shown when `analysis_running`)
- `get_active()` called via direct import at top of `main_area.py`, called inline per render

**URL validation:**
- Basic client-side check: non-empty AND starts with `http://` or `https://`
- Invalid URL: `st.warning()` inline below the input field (not inside st.status)
- Crawl button disabled when input is empty; validation warning shows when typed value fails the scheme check
- Backend errors surface via `st.status()` `state="error"`

### Claude's Discretion
- Exact session_state key names for crawl state tracking (`url_crawling`, `url_input`)
- Whether to call `st.rerun()` after successful crawl to refresh the Indexed Documents list
- Exact column width ratio for the URL input / Crawl button split

### Deferred Ideas (OUT OF SCOPE)
None — discussion stayed within phase scope.
</user_constraints>

---

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|-----------------|
| INGEST-04 | User can provide a website URL for the tool to crawl and index as internal context | Backend (`ingest(url=...)`) is fully implemented; only the sidebar UI widget is missing. Research confirms the widget insertion point, layout pattern, and feedback flow. |
| DASH-01 | User can access all functionality via a web dashboard (Streamlit) | URL crawl is the last missing dashboard-accessible function. The Run Analysis guard is a UX correctness gap (prevents RuntimeError path). Both close DASH-01 together. |
</phase_requirements>

---

## Summary

Phase 11 is a targeted two-file modification. The codebase is already 95% complete — the backend for URL ingestion (`ingest(url=...)`) has been working since Phase 1, and the identity guard condition (`get_active() is None`) is the only missing check in `main_area.py`. Both changes follow patterns already established in the dashboard codebase and require no new dependencies or architectural work.

The two deliverables are strictly additive: (1) a URL crawl block inserted into `render_docs_section()` in `sidebar.py` between the existing file uploader and the Indexed Documents list, and (2) an extended `submit_disabled` condition in `render_main_area()` in `main_area.py` that adds an identity guard. Testing follows the MagicMock-based pattern used in `test_identity_panel.py` — no Streamlit runtime required.

**Primary recommendation:** Implement in a single wave. Both changes are small and isolated enough that they can be written and tested together in one plan, with Wave 0 stubs for tests and Wave 1 for implementation.

---

## Standard Stack

### Core (already in project — no new installs needed)

| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| streamlit | project dep | All dashboard UI rendering | Established project dashboard framework |
| `business_generator.ingestion.manager.ingest` | internal | URL ingestion dispatch | Already routes `url=` kwarg to `ingest_url()` via `_ingest_url_str()` |
| `business_generator.identity.store.get_active` | internal | Check for pinned identity | Already imported in `sidebar.py`; needs import in `main_area.py` |
| `business_generator.ingestion.pipeline.IngestStatus` | internal | Status enum for crawl result checking | Already imported in `sidebar.py` |
| pytest + unittest.mock | dev dep | Unit testing with MagicMock | Established project test pattern; no Streamlit runtime needed |

**Installation:** None required — all dependencies exist.

---

## Architecture Patterns

### Recommended Project Structure

No new files needed. Modifications are:

```
src/business_generator/dashboard/
├── sidebar.py        # ADD: URL crawl block in render_docs_section()
└── main_area.py      # MODIFY: extend submit_disabled + add get_active import

tests/
├── test_url_crawl_ui.py    # NEW: URL crawl widget unit tests
└── test_run_analysis_guard.py  # NEW: Run Analysis guard unit tests
```

### Pattern 1: URL Crawl Block in render_docs_section()

**What:** Insert a new block in `render_docs_section()` between the file uploader loop and the `st.subheader("Indexed Documents")` line.

**When to use:** Every render pass of the sidebar.

**Insertion point:** After `finally: os.unlink(tmp_path)` block (line 145), before `st.subheader("Indexed Documents")` (line 150).

**Example layout (from CONTEXT.md decisions):**
```python
# --- URL crawl block ---
st.subheader("Crawl a URL")
url_input = st.session_state.get("url_input", "")
col1, col2 = st.columns([4, 1])
typed_url = col1.text_input("URL", value=url_input, key="url_input", label_visibility="collapsed")
is_crawling = st.session_state.get("url_crawling", False)
crawl_clicked = col2.button("Crawl", disabled=(not typed_url.strip()) or is_crawling)

# Validation: non-empty but invalid scheme
if typed_url.strip() and not (typed_url.startswith("http://") or typed_url.startswith("https://")):
    st.warning("URL must start with http:// or https://")
elif crawl_clicked and typed_url.strip() and not is_crawling:
    st.session_state["url_crawling"] = True
    with st.status("Crawling URL...") as status:
        result = ingest(url=typed_url.strip())
        if result.status == IngestStatus.SUCCESS:
            status.update(
                label=f"\u2714 {result.chunks_stored} chunks indexed",
                state="complete",
            )
            st.session_state["url_input"] = ""   # clear field on success
        else:
            status.update(
                label=f"\u2717 {_translate_error(result.error)}",
                state="error",
            )
    st.session_state["url_crawling"] = False
```

**Note on `st.rerun()` after success (Claude's Discretion):** Call `st.rerun()` after successful crawl to immediately refresh the Indexed Documents list below. This matches the pattern used after `remove_document()` (line 162 in current `sidebar.py`). Without it, the list won't update until the next natural rerun. Recommendation: call `st.rerun()` on SUCCESS only, not on failure.

**Note on column width ratio (Claude's Discretion):** Use `[4, 1]` — matches the existing doc list pattern (`col1, col2 = st.columns([4, 1])` at line 156). This is ~80%/~20% in a sidebar context.

**Note on session state key names (Claude's Discretion):** Use `url_crawling` (bool flag, mirrors `identity_generating`) and `url_input` (string value for the text input widget key). These are the names referenced in CONTEXT.md decisions; using them is the correct choice.

### Pattern 2: Run Analysis Guard in render_main_area()

**What:** Extend the `submit_disabled` condition at line 110 of `main_area.py` and add a conditional `help=` tooltip.

**Current code (line 110-111):**
```python
submit_disabled = st.session_state.get("analysis_running", False)
submitted = st.button("Run Analysis", disabled=submit_disabled, type="primary")
```

**Modified code:**
```python
from business_generator.identity.store import get_active   # add to top-of-file imports

# (inside render_main_area, at the existing submit_disabled location)
analysis_running = st.session_state.get("analysis_running", False)
no_identity = get_active() is None
submit_disabled = analysis_running or no_identity
submit_help = "Pin a company identity first" if no_identity else None
submitted = st.button("Run Analysis", disabled=submit_disabled, type="primary", help=submit_help)
```

**Important:** The `get_active` import must be added at the top of `main_area.py`, not inside `render_main_area()`. This matches the project's import style — `sidebar.py` already does `from business_generator.identity.store import get_active` at the module level (line 20).

**Why `help=` and not `st.info()`:** CONTEXT.md explicitly locks "Disabled button + tooltip only — no additional `st.info()` banner." The `help=` kwarg on `st.button()` renders as a tooltip on hover. This is the established pattern from Phase 9's Generate Identity button.

### Pattern 3: Test Structure (MagicMock, no Streamlit runtime)

**What:** Patch `st` module with `MagicMock()` and patch business logic imports to test UI logic in isolation.

**When to use:** All dashboard UI tests in this project.

**Example from `test_identity_panel.py` (established pattern):**
```python
from unittest.mock import MagicMock, patch

def test_example():
    mock_st = MagicMock()
    mock_st.session_state = {}
    mock_st.button.return_value = False
    mock_st.columns.return_value = (MagicMock(), MagicMock())

    # st.status context manager mock
    status_ctx = MagicMock()
    mock_st.status.return_value.__enter__ = MagicMock(return_value=status_ctx)
    mock_st.status.return_value.__exit__ = MagicMock(return_value=False)

    with (
        patch("business_generator.dashboard.sidebar.st", mock_st),
        patch("business_generator.dashboard.sidebar.ingest", return_value=...),
    ):
        from business_generator.dashboard.sidebar import render_docs_section
        render_docs_section()

    # assertions on mock_st calls
```

**Key pattern detail:** `st.status()` must be mocked as a context manager. Use `__enter__ = MagicMock(return_value=status_ctx)` and `__exit__ = MagicMock(return_value=False)`. The `status_ctx.update` mock then captures the `state=` kwarg for assertion.

### Anti-Patterns to Avoid

- **Importing `get_active` inside `render_main_area()`:** All major imports in `main_area.py` are deferred (e.g., `import streamlit as st` is inside the function), but domain imports go at the module level in all other dashboard files. `get_active` is a domain import — put it at the top of the file, not inside the function body.
- **Using `url_input` as `text_input` value without session state:** Streamlit text_input with a `key=` argument stores its value in session state automatically. Clearing the field after success requires setting `st.session_state["url_input"] = ""` before the next render, then relying on the key to pick it up. Do not manually pass `value=` if you are also using `key=` — they conflict. The correct pattern is: set the session_state key to `""` and let Streamlit read from it on the next render.
- **Calling `st.rerun()` inside a `with st.status()` block:** Calling `st.rerun()` inside the status context causes the context to close prematurely. Always call `st.rerun()` after the `with` block exits.
- **Showing the `help=` tooltip always:** The tooltip text "Pin a company identity first" should only appear when `no_identity` is True. When `analysis_running` is True (but identity exists), the button should be disabled with no tooltip. Use `help=submit_help` where `submit_help = "Pin a company identity first" if no_identity else None`.

---

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| URL scheme validation | Custom regex or urlparse | `str.startswith("http://") or str.startswith("https://")` | CONTEXT.md explicitly specifies this check; backend handles the rest |
| Spinner/progress feedback | Custom widget | `st.status()` context manager | Already used in `render_docs_section()` for file upload — identical pattern |
| Disabled button with tooltip | Overlay widget or workaround | `st.button(disabled=True, help="...")` | Streamlit native `help=` kwarg renders a tooltip; no workaround needed |
| URL crawl backend | Custom HTTP fetcher | `ingest(url=typed_url)` | `ingest()` already dispatches to crawl4ai via `_ingest_url_str()` — fully functional since Phase 1 |

**Key insight:** Both deliverables in this phase are pure UI wiring. The hard work (URL crawling, identity persistence) was done in Phases 1 and 2. This phase only adds the dashboard surface area.

---

## Common Pitfalls

### Pitfall 1: `st.text_input` Key vs. Value Conflict

**What goes wrong:** If you pass both `key="url_input"` and `value=st.session_state.get("url_input", "")` to `st.text_input()`, Streamlit raises a conflict error because the `key` already manages the value via session state.

**Why it happens:** Streamlit's `key=` parameter binds the widget's value bidirectionally to session state. The `value=` parameter only sets the initial default if the key doesn't exist yet.

**How to avoid:** Use `key="url_input"` alone. To clear the field after a successful crawl, set `st.session_state["url_input"] = ""` and call `st.rerun()`. Streamlit will read the new value on the next render.

**Warning signs:** `StreamlitAPIException: Values for st.text_input are not allowed.`

### Pitfall 2: Stale `get_active()` Result Mid-Render

**What goes wrong:** Calling `get_active()` once at the top of `render_main_area()` and caching the result may show a stale guard if the user pins an identity in the same render cycle (edge case).

**Why it happens:** Streamlit re-renders the entire page on each interaction. If `get_active()` is called early in the render and identity is pinned late in the same render (sidebar runs before main area), the guard correctly reads the new state.

**How to avoid:** Call `get_active()` inline at the point where `submit_disabled` is computed (per CONTEXT.md decision). Do not cache in a module-level variable.

**Warning signs:** Button appears disabled after identity is pinned on first load.

### Pitfall 3: MagicMock Session State Dict vs. Real Streamlit Session State

**What goes wrong:** Tests that use `mock_st.session_state = {}` and then check `mock_st.session_state["url_crawling"]` may fail because Streamlit code uses `st.session_state.setdefault()` or `st.session_state.get()`, which work on a plain dict but may behave differently in production.

**Why it happens:** `mock_st.session_state` is a real Python dict in tests, which is correct — Streamlit's `SessionState` is dict-like. The pattern works correctly.

**How to avoid:** Consistently pre-populate `mock_st.session_state` with the expected starting values in each test. Check what keys the function reads via `.get()` and include them.

### Pitfall 4: `st.rerun()` Called with `st` as MagicMock

**What goes wrong:** In tests, `st.rerun()` via a MagicMock does nothing and does not raise — this is correct. But if a test asserts that `rerun` was called, it must check `mock_st.rerun.assert_called()`.

**Why it happens:** `st.rerun()` aborts the current render script in production. In tests with MagicMock, it is a no-op.

**How to avoid:** Tests that care about rerun calls should assert `mock_st.rerun.assert_called_once()`. Tests that don't care can ignore it.

---

## Code Examples

### Verified Pattern: `st.status()` context manager mock (from test_identity_panel.py)

```python
# Source: tests/test_identity_panel.py (established in Phase 9)
status_ctx = MagicMock()
mock_st.status.return_value.__enter__ = MagicMock(return_value=status_ctx)
mock_st.status.return_value.__exit__ = MagicMock(return_value=False)

# After render:
status_ctx.update.assert_called_once()
call_kwargs = status_ctx.update.call_args[1]
assert call_kwargs.get("state") == "complete"
assert "chunks indexed" in call_kwargs.get("label", "")
```

### Verified Pattern: Button disabled check (from test_identity_panel.py)

```python
# Source: tests/test_identity_panel.py — test_generate_button_disabled_when_no_docs
generate_calls = [
    c for c in mock_st.button.call_args_list
    if c[1].get("key") == "identity_generate_btn"
]
assert len(generate_calls) == 1
assert generate_calls[0][1].get("disabled") is True
```

Apply same pattern for "run_analysis_btn" key in `test_run_analysis_guard.py`.

### Verified Pattern: ingest() with url= kwarg (from ingestion/manager.py)

```python
# Source: src/business_generator/ingestion/manager.py line 51-68
# Call signature:
result = ingest(url="https://example.com")
# Returns IngestResult with:
#   result.status   -> IngestStatus.SUCCESS | PARTIAL | FAILURE
#   result.chunks_stored  -> int
#   result.error    -> str | None  (on FAILURE)
```

### Verified Pattern: get_active() import in dashboard modules

```python
# Source: src/business_generator/dashboard/sidebar.py line 20
from business_generator.identity.store import get_active
# Used inline: identity = get_active()
# Returns CompanyIdentity | None
```

---

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| `use_container_width=True` on charts | `width="stretch"` | Streamlit 1.32 (deprecated) | Already handled in Phase 7-05; no change needed |
| Manual URL pattern matching | `str.startswith()` for scheme check | Phase 11 (simple by design) | Avoids over-engineering for a sidebar widget |

**Deprecated/outdated:**
- `st.experimental_rerun()`: Use `st.rerun()` — already used correctly in `sidebar.py`. No change needed.

---

## Validation Architecture

### Test Framework

| Property | Value |
|----------|-------|
| Framework | pytest (no version pin in pyproject.toml; current stable) |
| Config file | `pyproject.toml` `[tool.pytest.ini_options]` |
| Quick run command | `pytest tests/test_url_crawl_ui.py tests/test_run_analysis_guard.py -x` |
| Full suite command | `pytest tests/ -x` |

### Phase Requirements → Test Map

| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| INGEST-04 | URL text input renders in sidebar docs section | unit | `pytest tests/test_url_crawl_ui.py::test_url_input_renders -x` | Wave 0 |
| INGEST-04 | Crawl button disabled when input is empty | unit | `pytest tests/test_url_crawl_ui.py::test_crawl_button_disabled_when_empty -x` | Wave 0 |
| INGEST-04 | Warning shown for invalid URL scheme | unit | `pytest tests/test_url_crawl_ui.py::test_invalid_scheme_shows_warning -x` | Wave 0 |
| INGEST-04 | Successful crawl calls `ingest(url=...)` and shows complete status | unit | `pytest tests/test_url_crawl_ui.py::test_successful_crawl_calls_ingest -x` | Wave 0 |
| INGEST-04 | Failed crawl shows error status via `_translate_error` | unit | `pytest tests/test_url_crawl_ui.py::test_failed_crawl_shows_error -x` | Wave 0 |
| INGEST-04 | URL input clears after successful crawl | unit | `pytest tests/test_url_crawl_ui.py::test_url_input_clears_on_success -x` | Wave 0 |
| DASH-01 | Run Analysis button disabled when `get_active()` is None | unit | `pytest tests/test_run_analysis_guard.py::test_button_disabled_when_no_identity -x` | Wave 0 |
| DASH-01 | Run Analysis button shows tooltip only when no identity | unit | `pytest tests/test_run_analysis_guard.py::test_tooltip_shown_only_when_no_identity -x` | Wave 0 |
| DASH-01 | Run Analysis button disabled when `analysis_running` is True (pre-existing behavior) | unit | `pytest tests/test_run_analysis_guard.py::test_button_disabled_when_analysis_running -x` | Wave 0 |

### Sampling Rate
- **Per task commit:** `pytest tests/test_url_crawl_ui.py tests/test_run_analysis_guard.py -x`
- **Per wave merge:** `pytest tests/ -x`
- **Phase gate:** Full suite green before `/gsd:verify-work`

### Wave 0 Gaps

- [ ] `tests/test_url_crawl_ui.py` — covers INGEST-04 URL crawl widget behaviors (6 tests)
- [ ] `tests/test_run_analysis_guard.py` — covers DASH-01 Run Analysis guard behaviors (3 tests)

*(No framework install needed — pytest already configured in pyproject.toml)*

---

## Open Questions

1. **`st.rerun()` after successful crawl**
   - What we know: File remove already calls `st.rerun()` to refresh the doc list (sidebar.py line 162). Success on crawl should do the same.
   - What's unclear: Whether calling `st.rerun()` from inside the crawl block (after the `with st.status()`) causes a double-rerun with the status widget's own update.
   - Recommendation: Call `st.rerun()` after the `with st.status()` block exits (outside the context manager) and only on SUCCESS. This matches the Phase 9 identity generation pattern (line 257-258 in sidebar.py).

2. **Column ratio for URL input / Crawl button**
   - What we know: CONTEXT.md says ~80%/~20%. The existing doc list uses `[4, 1]`.
   - What's unclear: Whether `[4, 1]` is truly ~80%/~20% in Streamlit sidebar rendering vs. `[5, 1]`.
   - Recommendation: Use `[4, 1]` — it is the established pattern in the file for two-column sidebar rows. Exact pixel widths vary by viewport; the ratio is a stylistic preference.

---

## Sources

### Primary (HIGH confidence)
- `src/business_generator/dashboard/sidebar.py` — full source read; all patterns, imports, and insertion points confirmed
- `src/business_generator/dashboard/main_area.py` — full source read; exact line 110-111 for `submit_disabled` confirmed
- `src/business_generator/ingestion/manager.py` — `ingest(url=...)` signature and `IngestResult` return type confirmed
- `tests/test_identity_panel.py` — MagicMock pattern for `st.status()`, button disabled checks confirmed
- `tests/test_upload_handler.py` — `_translate_error()` test pattern confirmed
- `.planning/phases/11-dashboard-ux-gap-closure/11-CONTEXT.md` — all decisions confirmed

### Secondary (MEDIUM confidence)
- `pyproject.toml` — pytest configuration, testpaths, asyncio_mode confirmed
- `tests/conftest.py` — no dashboard-specific fixtures needed; existing fixtures are backend-focused

### Tertiary (LOW confidence)
- None

---

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH — all libraries already in use; no new dependencies
- Architecture: HIGH — insertion points and patterns read directly from source files
- Pitfalls: HIGH — identified from reading actual Streamlit patterns in the codebase
- Test map: HIGH — test names and commands derived from established test patterns in the project

**Research date:** 2026-03-19
**Valid until:** 2026-04-18 (30 days — Streamlit stable; no fast-moving dependencies)
