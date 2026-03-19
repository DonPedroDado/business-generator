# Phase 11: Dashboard UX Gap Closure - Context

**Gathered:** 2026-03-19
**Status:** Ready for planning

<domain>
## Phase Boundary

Two targeted additions to the dashboard:
1. URL crawl input in `sidebar.py:render_docs_section()` — user enters a URL and clicks "Crawl" to trigger `ingest(url=...)` with `st.status()` feedback
2. Run Analysis guard in `main_area.py:render_main_area()` — disable "Run Analysis" button when `get_active()` returns `None`, with tooltip "Pin a company identity first"

No new capabilities. Closes INGEST-04 and DASH-01 from the v1.0 audit. Also closes the critical integration gap: no guard on Run Analysis when no identity is pinned.

</domain>

<decisions>
## Implementation Decisions

### URL input placement
- Lives in `render_docs_section()` **below the file uploader and above the Indexed Documents list** — natural sequence: upload files → OR enter URL → see all indexed docs below
- `st.subheader("Crawl a URL")` label — matches the "Indexed Documents" subheader visual rhythm
- URL text input + Crawl button on the **same row** using col layout (~80% input / ~20% button) — matches the doc list col1/col2 pattern, compact in sidebar

### Crawl feedback UX
- `st.status("Crawling URL...")` while in progress — mirrors "Processing {filename}..." pattern
- On success: `status.update(label="✔ {result.chunks_stored} chunks indexed", state="complete")` — same pattern as file upload success
- On failure: `status.update(label="✗ {_translate_error(result.error)}", state="error")` — reuse existing error translator
- **URL input clears after successful crawl** — session state key reset on success; signals completion and readies field for another URL
- **Crawl button disables during crawl** — `url_crawling` session state flag (same pattern as `identity_generating` in Phase 9)

### Run Analysis guard
- Disabled button + tooltip only — no additional `st.info()` banner; consistent with Generate Identity button pattern (Phase 9)
- Two separate conditions OR'd: `submit_disabled = analysis_running OR (get_active() is None)`
- Tooltip text: `"Pin a company identity first"` (shown when identity is None; not shown when `analysis_running`)
- `get_active()` called via **direct import** at top of `main_area.py`, called inline per render — always reflects current state, same pattern as `sidebar.py`

### URL validation
- **Basic client-side check**: non-empty AND starts with `http://` or `https://`
- Invalid URL → `st.warning()` inline below the input field (not inside st.status)
- Crawl button disabled when input is empty; validation warning shows when typed value fails the scheme check
- Backend errors (network failure, timeout, crawl4ai errors) surface via `st.status()` `state="error"` as usual

### Claude's Discretion
- Exact session_state key names for crawl state tracking (`url_crawling`, `url_input`)
- Whether to call `st.rerun()` after successful crawl to refresh the Indexed Documents list
- Exact column width ratio for the URL input / Crawl button split

</decisions>

<code_context>
## Existing Code Insights

### Reusable Assets
- `sidebar.py:render_docs_section()` — the function to modify; `st.status()` pattern already established here for file upload
- `sidebar.py:_translate_error()` — reuse for URL crawl error translation
- `ingestion.manager.ingest(url=...)` — already dispatches to `ingest_url()` via `_ingest_url_str()`; the backend is ready
- `identity.store.get_active()` — already imported in `sidebar.py`; needs to be imported in `main_area.py`
- `main_area.py:render_main_area()` — line 110: `submit_disabled = st.session_state.get("analysis_running", False)` — this is where the guard extends

### Established Patterns
- `st.status()` with `state="complete"` / `state="error"` — established in `render_docs_section()` for file upload, Phase 9 for identity generation
- Session state flag for in-progress operations (`identity_generating = True/False`) — Phase 9 pattern to reuse for `url_crawling`
- Disabled button with `help=` tooltip when prerequisites aren't met — Phase 9's Generate Identity button pattern
- Two-column layout for sidebar rows — already used in doc list (`col1, col2 = st.columns([4, 1])`)

### Integration Points
- `render_docs_section()` in `sidebar.py` — URL crawl block inserted between `st.file_uploader()` block and `st.subheader("Indexed Documents")`
- `render_main_area()` in `main_area.py` — identity guard added at line ~110 where `submit_disabled` is computed; add `get_active` import at top of file
- `ingest()` in `ingestion.manager` — called with `url=` kwarg (not `path=`); same `IngestResult` return type with `.status`, `.chunks_stored`, `.error`

</code_context>

<specifics>
## Specific Ideas

- URL section visual layout (from discussion): `st.subheader("Crawl a URL")` → `col1, col2 = st.columns([4, 1])` → `col1.text_input(...)` + `col2.button("Crawl")`
- Crawl status label pattern: `"✔ {result.chunks_stored} chunks indexed"` (same as file upload success)
- Guard condition: `no_identity = get_active() is None` → `submit_disabled = analysis_running or no_identity` → `help="Pin a company identity first" if no_identity else None`

</specifics>

<deferred>
## Deferred Ideas

None — discussion stayed within phase scope.

</deferred>

---

*Phase: 11-dashboard-ux-gap-closure*
*Context gathered: 2026-03-19*
