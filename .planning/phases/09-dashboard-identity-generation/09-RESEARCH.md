# Phase 9: Dashboard Identity Generation - Research

**Researched:** 2026-03-17
**Domain:** Streamlit sidebar UI wiring — `sidebar.py` integration with `identity.manager`
**Confidence:** HIGH

---

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions

**Generation feedback**
- `st.status()` block — consistent with how document upload works in `render_docs_section()`
- Label while running: `"Generating company identity..."`
- On success: status updates to `✔ "Identity generated"`, then transitions to edit mode
- On failure: status updates inline to `✗ "Generation failed: [error message]"` — no separate `st.error()` banner
- Button is **disabled with a tooltip hint** (`"Upload documents first"`) when no documents are indexed — not hidden, so users know the feature exists; not silently enabled to avoid confusing dead-ends

**Draft display**
- After successful generation: **go directly into edit mode** — pre-populate all `ie_*` session_state keys from the generated draft and set `identity_edit_mode = True`
- No preview step — the existing field-by-field edit form is the review UX
- **Button label context-sensitive**: `"Approve & Pin"` when no prior identity exists (first-time); `"Save & Re-pin"` when overwriting an existing identity (existing behavior unchanged)
- **Caption at top of edit form**: `st.caption("AI-generated draft. Review all fields before pinning.")` — single line, sets expectations without dominating the UI

**Re-gen diff display (when identity already exists)**
- Show a **collapsed expander** above the edit form: `"View changes (old → new)"`
- Diff content rendered as `st.code(diff_text)` — unified diff format is readable as-is, no custom parsing needed
- If diff is **empty** (LLM produced identical result): show `st.info("No changes from prior version")` inside the expander — user still sees context and can re-pin or cancel

### Claude's Discretion
- Exact session_state key names for generation state tracking (e.g., `identity_generating`, `identity_draft`)
- Whether to disable the Generate button while generation is in progress (prevent double-click)
- Expander label punctuation and exact tooltip copy

### Deferred Ideas (OUT OF SCOPE)

None — discussion stayed within phase scope.
</user_constraints>

---

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|-----------------|
| IDENTITY-01 | Tool auto-generates a company identity summary from uploaded internal documents after ingestion | `identity.manager.generate_identity()` is implemented and stateless; sidebar must call it after the user clicks the Generate button |
| IDENTITY-02 | User can review and edit the auto-generated company identity summary before it is pinned | `render_identity_section()` edit mode with `ie_*` session_state already exists; Phase 9 pre-populates it from the generated draft instead of from an approved identity |
| DASH-04 | Dashboard displays the company identity summary with inline edit capability | The `identity is None` branch in `render_identity_section()` currently dead-ends at `st.info()`; Phase 9 replaces that branch with a generate-then-edit flow |
</phase_requirements>

---

## Summary

Phase 9 is a pure wiring phase — all backend logic already exists and is tested. The only file that changes is `sidebar.py`, with a small possible addition to `identity/manager.py` if any gap is discovered. The work is localised to one function: `render_identity_section()` in `sidebar.py`, specifically the `if identity is None:` branch (lines 213–214 in current code), which currently shows a dead-end `st.info()` and returns immediately.

The change pattern is well-established in this codebase. Document upload feedback uses `st.status()` blocks with `state="complete"` / `state="error"` exactly as specified for generation feedback. The two-step confirm (`identity_pending_save`) and `ie_*` session_state pattern for edit mode are already in the same function. Diff computation is available via `identity.manager.compute_diff()` which returns `""` on identical results, and the diff display goes inside a collapsed `st.expander()`.

The main risk is `st.button()` disabled-state mechanics in Streamlit and test harness complexity for the new session_state keys. Both are manageable with the established `unittest.mock` + `MagicMock` pattern already used in `test_identity_panel.py`.

**Primary recommendation:** Implement all changes inside `render_identity_section()` in `sidebar.py`. Add `generate_identity` to the existing `identity.manager` import line. No new files required.

---

## Standard Stack

### Core

| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| streamlit | installed (Phase 7) | UI framework — sidebar, status blocks, session_state | Already running; all widgets available |
| `identity.manager` | in-repo | `generate_identity()`, `approve_identity()`, `compute_diff()` | Stable public API surface per Phase 02-03 decision |
| `identity.store` | in-repo | `get_active()` already imported in sidebar | Unchanged |
| `ingestion.manager` | in-repo | `list_ingested_documents()` already imported in sidebar | Used to guard the Generate button |

### Supporting

| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| `unittest.mock` | stdlib | Patch `st`, `get_active`, `generate_identity` in tests | All sidebar unit tests use this pattern |

### Alternatives Considered

None applicable — the stack is fully locked by prior phases.

**Installation:** No new packages required.

---

## Architecture Patterns

### Recommended Project Structure

No new files. All changes in:

```
src/business_generator/dashboard/
└── sidebar.py          # modify render_identity_section() only

tests/
└── test_identity_panel.py   # add new test cases for generation flow
```

### Pattern 1: st.status() for long-running operations

**What:** Wrap blocking calls in `with st.status("...") as status:`, then call `status.update(label=..., state="complete"|"error")`.

**When to use:** Any operation that can take multiple seconds (LLM call, file ingestion). Consistent with `render_docs_section()`.

**Example (from existing `render_docs_section()`):**
```python
# Source: sidebar.py lines 91–139 (document upload)
with st.status(f"Processing {uf.name}...") as status:
    result = ingest(path=tmp_path)
    if result.status == IngestStatus.SUCCESS:
        status.update(label=f"\u2714 {uf.name} ...", state="complete")
    else:
        status.update(label=f"\u2717 {uf.name} ...", state="error")
```

For Phase 9, the equivalent is:
```python
with st.status("Generating company identity...") as status:
    result = generate_identity()
    if result.status == IdentityStatus.SUCCESS:
        status.update(label="\u2714 Identity generated", state="complete")
        # pre-populate ie_* keys and set identity_edit_mode = True
    else:
        status.update(label=f"\u2717 Generation failed: {result.error}", state="error")
```

### Pattern 2: Pre-populate ie_* keys and enter edit mode

**What:** Set all five `ie_*` session_state keys from the generated `CompanyIdentity`, then set `identity_edit_mode = True` and call `st.rerun()`.

**When to use:** After a successful `generate_identity()` call — transitions directly into the review edit form.

**Session state keys (verified from existing code):**

| Key | Type | Source field |
|-----|------|-------------|
| `ie_company_name` | `str` | `identity.company_name` |
| `ie_industry` | `str` | `identity.industry` |
| `ie_core_products` | `str` (newline-joined) | `"\n".join(identity.core_products)` |
| `ie_differentiators` | `str` (newline-joined) | `"\n".join(identity.differentiators)` |
| `ie_strategic_priorities` | `str` (newline-joined) | `"\n".join(identity.strategic_priorities)` |
| `ie_additional_context` | `str` | `identity.additional_context or ""` |
| `identity_edit_mode` | `bool` | Set to `True` |

This is the exact same population logic used in the "Edit Identity" button handler (sidebar.py lines 228–238), so the pattern is already proven.

### Pattern 3: Disabled button with tooltip

**What:** Use `st.button(..., disabled=True, help="Upload documents first")` when no documents are indexed.

**When to use:** Guard the Generate button when `len(list_ingested_documents()) == 0`.

**Example:**
```python
has_docs = len(list_ingested_documents()) > 0
st.button(
    "Generate Identity",
    key="identity_generate_btn",
    disabled=not has_docs,
    help="Upload documents first" if not has_docs else None,
)
```

Streamlit's `st.button()` `disabled` parameter is the standard approach. Confirmed present in Streamlit docs and used across the codebase (Phase 7 patterns).

### Pattern 4: Collapsed expander for diff display

**What:** `st.expander("View changes (old → new)", expanded=False)` containing `st.code(diff_text)` or `st.info("No changes from prior version")`.

**When to use:** When `identity is not None` before generation (re-generation case), after successful generation.

```python
diff_text = compute_diff(old_identity, result.identity)
with st.expander("View changes (old \u2192 new)", expanded=False):
    if diff_text:
        st.code(diff_text)
    else:
        st.info("No changes from prior version")
```

`compute_diff()` is already in `identity.store` and exposed via `identity.manager.compute_diff()`. It uses `difflib.unified_diff` and returns `""` on identical inputs — no additional null-check needed.

### Pattern 5: Context-sensitive button label in two-step confirm

**What:** The "Save" button in edit mode reads `"Approve & Pin"` (first-time) vs `"Save & Re-pin"` (overwrite). The confirm button reads `"Confirm Pin"` vs `"Confirm Re-pin"` accordingly.

**When to use:** Determined at render time by whether `get_active()` returned `None` before generation. Store this in session_state as `_ie_is_first_pin: bool` when entering edit mode.

```python
# Store first-pin context when entering edit mode post-generation
st.session_state["_ie_is_first_pin"] = (prior_identity is None)
```

Then in the edit form buttons:
```python
save_label = "Approve & Pin" if st.session_state.get("_ie_is_first_pin") else "Save & Re-pin"
confirm_label = "Confirm Pin" if st.session_state.get("_ie_is_first_pin") else "Confirm Re-pin"
```

The existing `col2.button("Save & Re-pin", ...)` in edit mode needs to become context-sensitive.

### Anti-Patterns to Avoid

- **Showing a second review step before edit mode:** Locked decision says "go directly into edit mode" — no intermediate preview card.
- **Using `st.error()` for generation failure:** Locked decision says failure goes inline into the `st.status()` block only.
- **Hiding the Generate button when no docs:** Button must be visible but `disabled=True` with tooltip — not hidden.
- **Calling `generate_identity()` directly (bypassing manager):** Per Phase 02-03 decision, all downstream phases import from `identity.manager`, not `identity.generator`.
- **Mutating session_state after `st.status()` completes without `st.rerun()`:** Streamlit requires `st.rerun()` to reflect session_state changes in the sidebar render loop.

---

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Unified diff between two identities | Custom JSON comparison | `identity.manager.compute_diff(old, new)` | Already handles empty diff, uses `difflib.unified_diff` with proper fromfile/tofile labels |
| LLM call for identity generation | Any custom LLM call | `identity.manager.generate_identity()` | Returns typed `IdentityResult`; handles NO_DOCUMENTS, LLM_ERROR, VALIDATION_ERROR cases |
| Approval persistence | Any direct SQLite write | `identity.store.approve_identity()` via `identity.manager.approve_identity()` | Handles versioning, pruning, and audit trail |
| Edit field assembly from session_state | Custom field-by-field extraction | `_identity_fields_from_session(st.session_state)` | Already exists in sidebar.py; handles list-type newline splitting |

**Key insight:** Every sub-problem in Phase 9 has an existing solution. The phase is entirely integration work, not construction work.

---

## Common Pitfalls

### Pitfall 1: st.status() context manager and st.rerun() interaction

**What goes wrong:** Calling `st.rerun()` inside a `with st.status(...) as status:` block before `status.update()` completes. The rerun fires before the status widget reaches its final `state`.

**Why it happens:** `st.rerun()` is a hard interrupt — it restarts the script from the top, abandoning the current execution context.

**How to avoid:** Call `status.update(state="complete")` fully before transitioning to edit mode. Set session_state keys inside the `with` block, then call `st.rerun()` **outside** the `with` block, or at the very end after the status update completes.

**Warning signs:** Status widget shows "running" spinner permanently after clicking Generate.

### Pitfall 2: Double-click protection on Generate button

**What goes wrong:** User clicks "Generate Identity" twice before Streamlit reruns; two concurrent LLM calls fire, and the second overwrites the first result in session_state with potentially different output.

**Why it happens:** Streamlit button state is not automatically locked. Each click triggers a full script rerun and the function is called again.

**How to avoid:** Track generation in-progress via a session_state flag (e.g., `identity_generating = True`). Disable the button while this flag is set. This is Claude's Discretion per CONTEXT.md.

**Warning signs:** User sees two competing status blocks; `ie_*` keys get overwritten mid-edit.

### Pitfall 3: `_ie_is_first_pin` session_state key not cleared on Cancel

**What goes wrong:** User clicks Generate (first-time), enters edit mode, then clicks Cancel. On next render, `_ie_is_first_pin = True` is still set, but `get_active()` now returns an identity (if a prior one was approved in a different session). The button label reads "Approve & Pin" incorrectly.

**Why it happens:** Cancel clears `identity_edit_mode` and `identity_pending_save` but not custom keys.

**How to avoid:** Clear `_ie_is_first_pin` (and `_ie_generation_diff`) in the Cancel handler alongside the existing cleanup:
```python
if col2.button("Cancel", key="identity_cancel_btn"):
    st.session_state["identity_edit_mode"] = False
    st.session_state["identity_pending_save"] = False
    st.session_state.pop("_ie_is_first_pin", None)
    st.session_state.pop("_ie_generation_diff", None)
    st.rerun()
```

### Pitfall 4: Importing `generate_identity` from wrong module

**What goes wrong:** `from business_generator.identity.generator import generate_identity` instead of `from business_generator.identity.manager import generate_identity`.

**Why it happens:** `generator.py` exposes `generate_identity` publicly, so the import works, but it bypasses the manager facade.

**How to avoid:** Always import from `identity.manager`. The existing sidebar.py import line already uses `identity.store.approve_identity` — extend the same line to add `generate_identity` from the manager.

**Warning signs:** Tests that patch `business_generator.identity.manager.generate_identity` fail to intercept calls made via the generator direct path.

### Pitfall 5: `list_ingested_documents()` is called on every render

**What goes wrong:** `list_ingested_documents()` hits ChromaDB metadata on every Streamlit rerun to check whether to disable the Generate button. In a test environment, this requires ChromaDB to be mocked even for tests that aren't testing document state.

**Why it happens:** Sidebar renders are frequent; every session_state update triggers a rerun.

**How to avoid:** Accept this — it matches the existing `render_docs_section()` pattern which also calls `list_ingested_documents()` on every render. In tests, patch `business_generator.dashboard.sidebar.list_ingested_documents` with a returning-list mock, same as the existing upload handler tests.

---

## Code Examples

### Adding generate_identity to the sidebar import

```python
# Source: sidebar.py — extend existing import (line 20)
# Before:
from business_generator.identity.store import get_active, approve_identity

# After:
from business_generator.identity.store import get_active, approve_identity
from business_generator.identity import manager as identity_manager
# then call: identity_manager.generate_identity(), identity_manager.compute_diff()
```

Or alternatively, extend the direct import:
```python
from business_generator.identity.manager import generate_identity, compute_diff
from business_generator.identity.store import get_active, approve_identity
```

Both are valid. The second keeps the pattern consistent with how `approve_identity` is currently imported directly from `store`. Choose based on planner's preference.

### IdentityResult fields accessed in sidebar

```python
# Source: identity/pipeline.py — IdentityResult dataclass
result.status          # IdentityStatus enum value
result.identity        # CompanyIdentity | None
result.error           # str | None — error message for display
result.source_chunks   # list[str] — chunk IDs; pass to approve_identity()
```

When `result.status == IdentityStatus.SUCCESS`, `result.identity` is guaranteed non-None.

When status is `NO_DOCUMENTS`, `LLM_ERROR`, or `VALIDATION_ERROR`, `result.error` contains a human-readable message safe for direct display.

### IdentityStatus import

```python
# Source: identity/pipeline.py
from business_generator.identity.pipeline import IdentityStatus
# Values: SUCCESS, NO_DOCUMENTS, LLM_ERROR, VALIDATION_ERROR, NOT_FOUND
```

### Two-step confirm button refactor (context-sensitive labels)

```python
# Inside render_identity_section() edit mode branch
is_first = st.session_state.get("_ie_is_first_pin", False)
save_label = "Approve & Pin" if is_first else "Save & Re-pin"
confirm_label = "Confirm Pin" if is_first else "Confirm Re-pin"

col1, col2 = st.columns(2)
if col1.button(save_label, key="identity_save_btn"):
    st.session_state["identity_pending_save"] = True
...
if st.button(confirm_label, key="identity_confirm_btn"):
    ...
    approve_identity(new_identity)
```

The `source_chunks` argument to `approve_identity` should be passed when approving a freshly-generated identity. Store `result.source_chunks` in session_state (e.g., `_ie_source_chunks`) during the generate step so they are available when the confirm button is clicked.

---

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| `render_identity_section()` dead-ends at `st.info()` when no identity | Phase 9 adds Generate flow in the `identity is None` branch | Phase 9 | Closes INTEGRATION-01 from v1.0 audit |
| `use_container_width` for charts | `width='stretch'` | Streamlit 1.32 | Already handled in Phase 07-05; note for test mock completeness |

**Deprecated/outdated:**
- `identity is None` branch returning immediately after `st.info()` — Phase 9 replaces this with the full generation flow.

---

## Open Questions

1. **Session_state key for storing source_chunks between generation and confirm**
   - What we know: `result.source_chunks` (list of chunk IDs) should be passed to `approve_identity()` for traceability.
   - What's unclear: The existing re-pin flow doesn't pass source_chunks (it passes `[]` via `identity_manager.approve_identity(identity, source_chunks or [])`). For consistency, Phase 9 could store them in `_ie_source_chunks` session_state key.
   - Recommendation: Store in `_ie_source_chunks` when entering edit mode from generation. Clear it in Cancel handler. Planner decides whether to include source_chunks or pass `[]` for simplicity.

2. **Whether to show the diff expander when entering edit mode from generation (first-time case)**
   - What we know: The diff expander is specified for the re-generation case (when `identity is not None`). First-time has no `old_identity` to diff against.
   - What's unclear: CONTEXT.md does not explicitly address the first-time case for the expander.
   - Recommendation: Skip the diff expander entirely when `_ie_is_first_pin = True`. The `st.caption("AI-generated draft. Review all fields before pinning.")` at the top of the edit form is sufficient context for first-time users.

---

## Validation Architecture

### Test Framework

| Property | Value |
|----------|-------|
| Framework | pytest (existing, all phases) |
| Config file | `pyproject.toml` (standard pytest config) |
| Quick run command | `pytest tests/test_identity_panel.py -x` |
| Full suite command | `pytest tests/ -x` |

### Phase Requirements to Test Map

| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| IDENTITY-01 | `render_identity_section()` calls `generate_identity()` when button clicked | unit | `pytest tests/test_identity_panel.py::test_generate_button_calls_generate_identity -x` | Wave 0 |
| IDENTITY-01 | Generation failure renders inline in st.status (no st.error) | unit | `pytest tests/test_identity_panel.py::test_generation_failure_uses_status_not_error -x` | Wave 0 |
| IDENTITY-02 | Successful generation pre-populates ie_* keys and sets identity_edit_mode=True | unit | `pytest tests/test_identity_panel.py::test_generation_success_enters_edit_mode -x` | Wave 0 |
| IDENTITY-02 | First-time approve calls approve_identity() and clears edit mode | unit | `pytest tests/test_identity_panel.py::test_first_time_approve_pins_identity -x` | Wave 0 |
| DASH-04 | Generate button disabled (with tooltip) when no documents indexed | unit | `pytest tests/test_identity_panel.py::test_generate_button_disabled_when_no_docs -x` | Wave 0 |
| DASH-04 | Generate button enabled when documents are indexed | unit | `pytest tests/test_identity_panel.py::test_generate_button_enabled_when_docs_present -x` | Wave 0 |
| DASH-04 | Re-gen diff displayed in collapsed expander when prior identity exists | unit | `pytest tests/test_identity_panel.py::test_regen_diff_shown_in_expander -x` | Wave 0 |

### Sampling Rate

- **Per task commit:** `pytest tests/test_identity_panel.py -x`
- **Per wave merge:** `pytest tests/ -x`
- **Phase gate:** Full suite green before `/gsd:verify-work`

### Wave 0 Gaps

- [ ] `tests/test_identity_panel.py` — all 7 new test cases listed above; file already exists with 7 pre-existing tests covering display/edit mode; new tests are additive

*(Existing test file is present — no new test file needed, just new test functions appended to `test_identity_panel.py`)*

---

## Sources

### Primary (HIGH confidence)

- `src/business_generator/dashboard/sidebar.py` — full implementation read; `render_identity_section()`, `render_docs_section()`, `_identity_fields_from_session()` patterns verified directly
- `src/business_generator/identity/manager.py` — `generate_identity()`, `approve_identity()`, `compute_diff()` signatures verified
- `src/business_generator/identity/generator.py` — `IdentityResult` return values and error cases verified
- `src/business_generator/identity/pipeline.py` — `IdentityStatus` enum values and `IdentityResult` dataclass fields verified
- `src/business_generator/identity/store.py` — `compute_diff()` implementation verified; returns `""` on identical inputs
- `src/business_generator/identity/models.py` — `CompanyIdentity` fields verified (company_name, industry, core_products, differentiators, strategic_priorities, additional_context)
- `tests/test_identity_panel.py` — existing test pattern verified; all 7 existing tests use `MagicMock` + `patch` for `st` and `get_active`
- `tests/conftest.py` — `tmp_identity_db`, `mock_llm_response` fixture patterns verified

### Secondary (MEDIUM confidence)

- Streamlit `st.button(disabled=True, help="...")` — standard API, consistent with Phase 7 implementation context in STATE.md

### Tertiary (LOW confidence)

- None

---

## Metadata

**Confidence breakdown:**

- Standard stack: HIGH — all libraries are in-repo, already installed, already used
- Architecture: HIGH — all patterns verified from live source code
- Pitfalls: HIGH — derived from direct code inspection of the existing `render_identity_section()` and Phase 7 patterns

**Research date:** 2026-03-17
**Valid until:** 2026-04-17 (stable codebase; no external library version concerns)
