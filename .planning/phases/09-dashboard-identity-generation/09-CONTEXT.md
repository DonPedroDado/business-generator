# Phase 9: Dashboard Identity Generation - Context

**Gathered:** 2026-03-17
**Status:** Ready for planning

<domain>
## Phase Boundary

Wire up the dashboard sidebar so first-time users can trigger company identity generation from the UI. Add a "Generate Identity" button to the Company Identity section, call `identity.manager.generate_identity()`, show the draft in edit mode for review, and approve it using the existing re-pin flow. Closes INTEGRATION-01 from the v1.0 audit — `sidebar.py` currently never calls `generate_identity()`.

</domain>

<decisions>
## Implementation Decisions

### Generation feedback
- `st.status()` block — consistent with how document upload works in `render_docs_section()`
- Label while running: `"Generating company identity..."`
- On success: status updates to `✔ "Identity generated"`, then transitions to edit mode
- On failure: status updates inline to `✗ "Generation failed: [error message]"` — no separate `st.error()` banner
- Button is **disabled with a tooltip hint** (`"Upload documents first"`) when no documents are indexed — not hidden, so users know the feature exists; not silently enabled to avoid confusing dead-ends

### Draft display
- After successful generation: **go directly into edit mode** — pre-populate all `ie_*` session_state keys from the generated draft and set `identity_edit_mode = True`
- No preview step — the existing field-by-field edit form is the review UX
- **Button label context-sensitive**: `"Approve & Pin"` when no prior identity exists (first-time); `"Save & Re-pin"` when overwriting an existing identity (existing behavior unchanged)
- **Caption at top of edit form**: `st.caption("AI-generated draft. Review all fields before pinning.")` — single line, sets expectations without dominating the UI

### Re-gen diff display (when identity already exists)
- Show a **collapsed expander** above the edit form: `"View changes (old → new)"`
- Diff content rendered as `st.code(diff_text)` — unified diff format is readable as-is, no custom parsing needed
- If diff is **empty** (LLM produced identical result): show `st.info("No changes from prior version")` inside the expander — user still sees context and can re-pin or cancel

### Claude's Discretion
- Exact session_state key names for generation state tracking (e.g., `identity_generating`, `identity_draft`)
- Whether to disable the Generate button while generation is in progress (prevent double-click)
- Expander label punctuation and exact tooltip copy

</decisions>

<specifics>
## Specific Ideas

- Disabled button with tooltip is the Phase 7 doc-upload pattern in reverse — the uploader widget already handles empty state; identity generation should feel equally guided
- `"Approve & Pin"` vs `"Save & Re-pin"` label distinction comes directly from Phase 2 context: "the Approve & Pin metaphor is intentional — users should feel that pinning is a deliberate act"
- The collapsed expander for diffs keeps sidebar height stable — sidebar is already dense; an open diff panel would be disruptive

</specifics>

<code_context>
## Existing Code Insights

### Reusable Assets
- `sidebar.py:render_identity_section()` — all edit mode logic (`ie_*` session_state, two-step confirm, `approve_identity()`) already exists; Phase 9 modifies this function to add generation flow
- `identity.manager.generate_identity()` — the LLM generation call; returns `IdentityResult` with `.status`, `.identity`, `.error`
- `identity.manager.compute_diff(old, new)` — returns unified diff string; already accounts for empty diff (returns `""`)
- `identity.store.get_active()` — used at top of `render_identity_section()` to check if identity exists; drives generation vs. display branch
- `ingestion.manager.list_ingested_documents()` — used in `render_docs_section()`; check `len(list_ingested_documents()) > 0` to enable/disable the Generate button

### Established Patterns
- `st.status()` with `state="complete"` / `state="error"` — used in `render_docs_section()` for per-file ingestion; exact same pattern for generation feedback
- `ie_*` session_state keys — already defined for all five `CompanyIdentity` fields; pre-populate from generated draft to enter edit mode
- `identity_edit_mode` flag — already drives display vs. edit branch in `render_identity_section()`; generation sets this flag after pre-populating fields
- Two-step confirm with `identity_pending_save` — exists for re-pin; keep for first-time approve too (Phase 2: "No analysis runs with a draft/unapproved identity")

### Integration Points
- `render_identity_section()` in `sidebar.py` — Phase 9 adds a generation branch to the `identity is None` case (currently just `st.info("No company identity pinned yet. Upload documents first.")`)
- `identity.manager` — import `generate_identity` alongside the existing `approve_identity` import in `sidebar.py`
- No new files expected — all changes confined to `sidebar.py` and possibly a small addition to `identity/manager.py` if any gap is found

</code_context>

<deferred>
## Deferred Ideas

None — discussion stayed within phase scope.

</deferred>

---

*Phase: 09-dashboard-identity-generation*
*Context gathered: 2026-03-17*
