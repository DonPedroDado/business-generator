# Phase 7: Web Dashboard - Research

**Researched:** 2026-03-15
**Domain:** Streamlit + FastAPI SSE streaming, SQLite history, Plotly rendering
**Confidence:** HIGH

---

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions

**App layout structure**
- Sidebar + main content — sidebar holds document management and company identity; main area holds blend ratio slider, question input, and report output
- Sidebar contains: Documents section (upload + file list) and Company Identity section (summary text + edit button)
- Main area contains: Blend ratio slider with live preview, question input, Run Analysis button, and report output below
- Analysis history lives as a collapsible "Past Analyses" section at the bottom of the sidebar
- Report output appears below the question form on the same page — it pushes down after submission, no navigation needed

**Analysis progress UX — stage log**
- Live scrolling log showing each stage as it completes with timing:
  ```
  ✔ Fetching news articles (NewsAPI)         2.1s
  ◆ Fetching stock data (yfinance)...
  ○ Fetching Reddit sentiment
  ○ SEC filings
  ○ Blending results
  ○ Generating report
  ```
- Failures appear inline in the stage log: e.g., `✗ NewsAPI failed: invalid API key`. Partial results from other stages still proceed and display
- Blend ratio source distribution preview is live: as user drags the slider, a text preview updates ("Est. ~14 market / ~6 internal signals")

**History browser**
- History entry shows: question (truncated), date, and blend ratio — e.g., "Should we expand into SEA? · 2026-03-15 · 70% market"
- Clicking an entry loads the saved report in the main area; question and blend ratio are pre-filled in the form
- Available actions: View (loads report) + Re-run (re-submits same question + blend ratio with fresh data) + Delete

**Visual style**
- Streamlit default theme with light customization only — custom colors for key UI moments: active blend slider highlight, status symbols in the stage log (✔/◆/✗/○), and warning banners
- Blend ratio slider styled with labeled endpoints ("Market ← → Internal") and live percentage text below: "70% market / 30% internal"
- Warnings (AnalysisResult.warnings) render as `st.warning()` yellow banners above the report section — prominent, non-blocking

**Phase 6 contracts**
- `ChartSpec.data = fig.to_dict()` — Phase 7 calls `go.Figure(chart_spec.data)` directly, no chart redesign needed
- `AnalysisResult.warnings` is already typed `list[str]` — iterate and emit one `st.warning()` per entry above the report
- Phase 4 decision: asyncpraw must run inside the FastAPI backend event loop (not the Streamlit process) — the FastAPI SSE backend is load-bearing for this reason

### Claude's Discretion

- Exact Streamlit layout within sidebar sections (expanders vs flat sections)
- Specific colors for the stage log status symbols
- How the live source distribution estimate is calculated (simple proportional estimate is fine)
- SQLite schema for analysis history storage
- Exact field truncation length for history list entries
- Whether the Re-run action prompts for confirmation or runs immediately

### Deferred Ideas (OUT OF SCOPE)

None — discussion stayed within phase scope.
</user_constraints>

---

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|-----------------|
| DASH-01 | User can access all functionality via a web dashboard (Streamlit) | Plan 07-01: scaffold + single-command launch via __main__.py |
| DASH-02 | Dashboard includes document upload with per-file ingestion progress and error feedback | Plan 07-02: st.file_uploader + tempfile + IngestResult mapping |
| DASH-03 | Dashboard includes the blend ratio slider that controls retrieval weighting | Plan 07-04: st.slider + live source distribution preview via session_state |
| DASH-04 | Dashboard displays the company identity summary with inline edit capability | Plan 07-03: identity.store.get_active() + identity.store.approve_identity() + re-pin confirmation |
| DASH-05 | Dashboard renders the complete report with charts and source links | Plan 07-05: st.plotly_chart(go.Figure(chart_spec.data)) + collapsible citation panel + SQLite history |
</phase_requirements>

---

## Summary

Phase 7 builds on a fully complete backend (Phases 1–6) to expose all pipeline functionality through a Streamlit web dashboard backed by a FastAPI SSE streaming backend. The core architectural decision — already locked — is that the FastAPI backend process is mandatory because asyncpraw (Reddit fetcher) must run inside a proper asyncio event loop that Streamlit cannot provide. This means Phase 7 is a two-process application launched from a single Python entrypoint.

The technical stack is well-defined: Streamlit 1.32.0, FastAPI 0.123.10, uvicorn 0.40.0, sse-starlette 3.1.1, and httpx-sse 0.4.3 are all already installed. Plotly 5.22.0 is already a project dependency. The only new dependency is sse-starlette for the FastAPI SSE endpoint. The `st.plotly_chart()` API accepts `go.Figure` objects, and `go.Figure(chart_spec.data)` reconstructs a Plotly figure from any ChartSpec produced by Phase 6 — this is the confirmed integration path.

The analysis history feature requires a new SQLite database (`data/analysis_history.db`) with a simple schema: one table storing question, blend_ratio, report_json (serialized AnalysisResult), and created_at. The identity panel maps directly to the existing `identity.store` CRUD API — `get_active()`, `approve_identity()`, `save_draft()`. The document upload panel maps to `ingestion.manager.ingest()`, `list_ingested_documents()`, and `remove_document()`.

**Primary recommendation:** Use `subprocess.Popen` in `src/business_generator/__main__.py` to launch both `uvicorn` (FastAPI backend on port 8001) and `streamlit run` (Streamlit app on port 8501) from a single `python -m business_generator` command. The Streamlit app communicates with FastAPI exclusively over HTTP/SSE — no direct imports across process boundary for the async pipeline.

---

## Standard Stack

### Core (all already installed)

| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| streamlit | 1.32.0 | Web dashboard UI — widgets, layout, state | Locked decision; installed |
| fastapi | 0.123.10 | SSE streaming backend; asyncpraw event loop host | Locked decision; installed |
| uvicorn | 0.40.0 | ASGI server for FastAPI | Standard FastAPI runner; installed |
| sse-starlette | 3.1.1 | `EventSourceResponse` for SSE endpoints in FastAPI | Standard FastAPI SSE library; installed |
| httpx-sse | 0.4.3 | SSE client in Streamlit side (consume FastAPI stream) | Already installed; pairs with httpx |
| plotly | 5.22.0 | Chart rendering via `go.Figure` | Already a project dep (Phase 6 charts) |
| python-multipart | 0.0.21 | FastAPI file upload form parsing | Already installed |
| aiosqlite | (existing) | Async SQLite for analysis history in FastAPI context | Already a project dep (Phase 4 cache) |
| sqlite3 | stdlib | Sync SQLite for analysis history read in Streamlit | stdlib; no install needed |

### No New Dependencies Required

All packages needed for Phase 7 are already installed. The `pyproject.toml` only needs:
- `sse-starlette` added to `dependencies` (currently installed but not pinned)
- `streamlit` added to `dependencies` (currently installed but not pinned)

**Verification command:**
```bash
pip show streamlit fastapi uvicorn sse-starlette httpx-sse plotly python-multipart
```

---

## Architecture Patterns

### Recommended Project Structure

```
src/business_generator/
├── __main__.py              # Single-command launcher: spawns uvicorn + streamlit
├── dashboard/
│   ├── __init__.py
│   ├── app.py               # Streamlit app entrypoint (streamlit run points here)
│   ├── sidebar.py           # Sidebar: documents, identity, history sections
│   ├── main_area.py         # Main area: blend slider, question input, report display
│   ├── sse_client.py        # httpx-sse consumer that feeds stage log st.empty()
│   └── history_db.py        # SQLite CRUD for analysis history (sync, data/analysis_history.db)
├── backend/
│   ├── __init__.py
│   ├── server.py            # FastAPI app, lifespan (asyncpraw init), /analyze SSE endpoint
│   └── pipeline_runner.py   # Async pipeline: fetch → blend → report, yields stage events
└── ... (existing modules)
```

### Pattern 1: Two-Process Single-Command Launch

**What:** `python -m business_generator` spawns uvicorn (FastAPI on 8001) and streamlit (on 8501) as subprocesses and waits for both.

**When to use:** Required because asyncpraw needs an asyncio event loop that Streamlit's threading model cannot safely provide.

```python
# src/business_generator/__main__.py
import subprocess
import sys
import signal
import time

BACKEND_PORT = 8001
FRONTEND_PORT = 8501

def main():
    backend = subprocess.Popen([
        sys.executable, "-m", "uvicorn",
        "business_generator.backend.server:app",
        "--host", "127.0.0.1",
        "--port", str(BACKEND_PORT),
    ])
    frontend = subprocess.Popen([
        sys.executable, "-m", "streamlit", "run",
        "src/business_generator/dashboard/app.py",
        "--server.port", str(FRONTEND_PORT),
        "--server.headless", "true",
    ])

    def _shutdown(sig, frame):
        backend.terminate()
        frontend.terminate()
        sys.exit(0)

    signal.signal(signal.SIGINT, _shutdown)
    signal.signal(signal.SIGTERM, _shutdown)

    backend.wait()
    frontend.wait()

if __name__ == "__main__":
    main()
```

### Pattern 2: FastAPI SSE Endpoint (Stage Log Events)

**What:** FastAPI async generator yields stage events as JSON SSE, one per pipeline stage. The Streamlit client consumes this stream and updates `st.empty()` in a loop.

**When to use:** Any long-running analysis operation where the user needs live stage feedback.

```python
# src/business_generator/backend/server.py
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.sse import EventSourceResponse, ServerSentEvent
import asyncpraw

_reddit_client = None

@asynccontextmanager
async def lifespan(app: FastAPI):
    global _reddit_client
    # asyncpraw must be created inside FastAPI's asyncio event loop
    _reddit_client = asyncpraw.Reddit(...)
    yield
    await _reddit_client.close()

app = FastAPI(lifespan=lifespan)

@app.post("/analyze")
async def analyze(request: AnalyzeRequest) -> EventSourceResponse:
    async def generate():
        async for event in run_pipeline(request, _reddit_client):
            yield ServerSentEvent(data=event.model_dump_json(), event=event.stage)
    return EventSourceResponse(generate())
```

```python
# Stage event schema
from pydantic import BaseModel
from typing import Literal

class StageEvent(BaseModel):
    stage: str           # e.g. "news", "stock", "blend", "report", "done", "error"
    status: Literal["running", "done", "failed"]
    message: str         # human-readable text for stage log
    elapsed_s: float     # seconds since pipeline start
    payload: dict = {}   # optional: on "done" event, contains serialized AnalysisResult
```

### Pattern 3: Streamlit SSE Consumer with Live Stage Log

**What:** `httpx.stream()` in a `with` block iterates SSE events; `st.empty()` is updated on each event to render the scrolling stage log.

**When to use:** Consuming the FastAPI SSE stream from inside Streamlit's synchronous script execution.

```python
# src/business_generator/dashboard/sse_client.py
import httpx
import json

BACKEND_URL = "http://127.0.0.1:8001"

def stream_analysis(question: str, blend_ratio: float, stage_log_placeholder):
    """Stream analysis from FastAPI backend; update stage_log_placeholder per event.
    Returns the final AnalysisResult payload dict, or raises on error.
    """
    stages = {}  # stage_name -> StageEvent dict
    result_payload = None

    with httpx.stream(
        "POST",
        f"{BACKEND_URL}/analyze",
        json={"question": question, "blend_ratio": blend_ratio},
        timeout=300.0,
    ) as response:
        for line in response.iter_lines():
            if not line.startswith("data:"):
                continue
            event = json.loads(line[5:].strip())
            stages[event["stage"]] = event
            # Re-render the stage log on every event
            stage_log_placeholder.markdown(_render_stage_log(stages))
            if event["stage"] == "done":
                result_payload = event["payload"]
            elif event["stage"] == "error":
                raise RuntimeError(event["message"])

    return result_payload

def _render_stage_log(stages: dict) -> str:
    """Render the ✔/◆/○/✗ stage log as markdown."""
    STAGE_ORDER = ["news", "stock", "reddit", "edgar", "rss", "trends", "blend", "report"]
    lines = []
    for stage in STAGE_ORDER:
        ev = stages.get(stage)
        if ev is None:
            lines.append(f"○ {stage.capitalize()}")
        elif ev["status"] == "running":
            lines.append(f"◆ {ev['message']}...")
        elif ev["status"] == "done":
            lines.append(f"✔ {ev['message']}  {ev['elapsed_s']:.1f}s")
        elif ev["status"] == "failed":
            lines.append(f"✗ {ev['message']}")
    return "\n\n".join(lines)  # blank lines between items for readability
```

### Pattern 4: File Upload + Per-File Ingestion Feedback

**What:** `st.file_uploader(accept_multiple_files=True)` returns a list of `UploadedFile` objects. Each file is saved to a `tempfile.NamedTemporaryFile`, passed to `ingest()`, and the result mapped to user-readable feedback.

**When to use:** Document upload panel (DASH-02).

```python
import tempfile, os
from business_generator.ingestion.manager import ingest
from business_generator.ingestion.pipeline import IngestStatus

uploaded_files = st.file_uploader(
    "Upload documents",
    type=["pdf", "docx", "xlsx", "csv"],
    accept_multiple_files=True,
)

if uploaded_files:
    for uf in uploaded_files:
        with st.status(f"Processing {uf.name}...") as status:
            with tempfile.NamedTemporaryFile(
                delete=False, suffix=os.path.splitext(uf.name)[1]
            ) as tmp:
                tmp.write(uf.getvalue())
                tmp_path = tmp.name
            try:
                result = ingest(path=tmp_path)
            finally:
                os.unlink(tmp_path)  # always clean up temp file

            if result.status == IngestStatus.SUCCESS:
                status.update(label=f"✔ {uf.name} — {result.chunks_stored} chunks indexed", state="complete")
            elif result.status == IngestStatus.PARTIAL:
                status.update(label=f"◑ {uf.name} — partial ({result.chunks_stored} chunks, {len(result.warnings)} warnings)", state="complete")
                for w in result.warnings:
                    st.warning(w)
            else:
                status.update(label=f"✗ {uf.name} — {_translate_error(result.error)}", state="error")
```

**Error translation function:** Map raw technical error strings to plain-language messages for the user.

```python
def _translate_error(error: str | None) -> str:
    """Convert IngestResult.error to plain-language feedback."""
    if not error:
        return "Unknown error"
    if "scanned" in error.lower() or "word count" in error.lower():
        return "PDF appears to be a scanned image — text extraction failed. Try a text-based PDF."
    if "unsupported file type" in error.lower():
        return "File type not supported. Use PDF, DOCX, XLSX, or CSV."
    if "permission" in error.lower():
        return "Could not read the file — check file permissions."
    return error  # fallback: show raw error
```

### Pattern 5: Plotly Chart Rendering from ChartSpec

**What:** `ChartSpec.data` is a Plotly figure dict (from `fig.to_dict()`). Reconstruct with `go.Figure(chart_spec.data)` and pass to `st.plotly_chart()`.

**When to use:** Report display section (DASH-05). Verified against Phase 6 contract.

```python
import plotly.graph_objects as go

for chart_spec in analysis_result.charts_data:
    fig = go.Figure(chart_spec.data)
    st.subheader(chart_spec.title)
    st.plotly_chart(fig, width="stretch")
```

**Key API note:** `use_container_width` is deprecated in Streamlit 1.32. Use `width="stretch"` instead.

### Pattern 6: Identity Panel — Display, Edit, Re-pin

**What:** Read active identity via `identity.store.get_active()`. Display as formatted text. "Edit" button enters edit mode (text areas per field). "Save & Re-pin" calls `identity.store.approve_identity()` with edited data. Confirmation step uses `st.session_state` flag.

```python
from business_generator.identity.store import get_active, approve_identity
from business_generator.identity.models import CompanyIdentity

identity = get_active()
if identity is None:
    st.info("No company identity pinned yet. Upload documents first.")
else:
    if not st.session_state.get("identity_edit_mode", False):
        # Display mode
        st.markdown(f"**{identity.company_name}** — {identity.industry}")
        st.markdown("**Products:** " + ", ".join(identity.core_products))
        if st.button("Edit Identity"):
            st.session_state["identity_edit_mode"] = True
            st.rerun()
    else:
        # Edit mode
        company_name = st.text_input("Company Name", value=identity.company_name)
        # ... other fields as text_area for list fields
        col1, col2 = st.columns(2)
        if col1.button("Save & Re-pin"):
            st.session_state["identity_pending_save"] = True
        if st.session_state.get("identity_pending_save"):
            st.warning("Confirm re-pinning this identity? All future analyses will use it.")
            if st.button("Confirm"):
                new_identity = CompanyIdentity(company_name=company_name, ...)
                approve_identity(new_identity)
                st.session_state["identity_edit_mode"] = False
                st.session_state["identity_pending_save"] = False
                st.rerun()
        if col2.button("Cancel"):
            st.session_state["identity_edit_mode"] = False
            st.rerun()
```

### Pattern 7: Analysis History — SQLite Schema and Browser

**What:** New SQLite table in `data/analysis_history.db`. Sidebar displays history entries as buttons; clicking loads report into session_state. Streamlit reads synchronously from SQLite.

```python
# src/business_generator/dashboard/history_db.py
import sqlite3, json, dataclasses
from pathlib import Path
from datetime import datetime, timezone

HISTORY_DB_PATH = Path(__file__).resolve().parents[3] / "data" / "analysis_history.db"

_SCHEMA = """
CREATE TABLE IF NOT EXISTS analysis_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    question TEXT NOT NULL,
    blend_ratio REAL NOT NULL,
    result_json TEXT NOT NULL,   -- JSON-serialized AnalysisResult
    created_at TEXT NOT NULL     -- ISO-8601 UTC timestamp
);
"""

def init_db():
    HISTORY_DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(str(HISTORY_DB_PATH)) as conn:
        conn.executescript(_SCHEMA)

def save_analysis(question: str, blend_ratio: float, result_dict: dict) -> int:
    with sqlite3.connect(str(HISTORY_DB_PATH)) as conn:
        cur = conn.execute(
            "INSERT INTO analysis_history (question, blend_ratio, result_json, created_at) VALUES (?, ?, ?, ?)",
            (question, blend_ratio, json.dumps(result_dict), datetime.now(timezone.utc).isoformat()),
        )
        return cur.lastrowid

def list_analyses(limit: int = 50) -> list[dict]:
    with sqlite3.connect(str(HISTORY_DB_PATH)) as conn:
        conn.row_factory = sqlite3.Row
        rows = conn.execute(
            "SELECT id, question, blend_ratio, created_at FROM analysis_history ORDER BY id DESC LIMIT ?",
            (limit,),
        ).fetchall()
        return [dict(r) for r in rows]

def get_analysis(id: int) -> dict | None:
    with sqlite3.connect(str(HISTORY_DB_PATH)) as conn:
        conn.row_factory = sqlite3.Row
        row = conn.execute(
            "SELECT * FROM analysis_history WHERE id = ?", (id,)
        ).fetchone()
        return dict(row) if row else None

def delete_analysis(id: int) -> None:
    with sqlite3.connect(str(HISTORY_DB_PATH)) as conn:
        conn.execute("DELETE FROM analysis_history WHERE id = ?", (id,))
```

### Pattern 8: Blend Ratio Slider with Live Preview

**What:** `st.slider` with `on_change` callback updates a text preview in `st.session_state`. Preview uses `get_collection_status()` counts to estimate signal distribution.

```python
from business_generator.retrieval.query import get_collection_status

# Called once per page load to get collection sizes for preview estimation
@st.cache_data(ttl=30)  # refresh every 30 seconds
def _get_collection_counts():
    return get_collection_status()

blend = st.slider(
    "Blend Ratio",
    min_value=0,
    max_value=100,
    value=st.session_state.get("blend_ratio", 70),
    format="%d%%",
    help="Market ← → Internal",
)
st.session_state["blend_ratio"] = blend

counts = _get_collection_counts()
market_total = counts["market_data_count"]
internal_total = counts["internal_docs_count"]
total = max(market_total + internal_total, 1)
k = 10  # default retrieval k
est_market = round(k * blend / 100)
est_internal = k - est_market
st.caption(f"{blend}% market / {100 - blend}% internal  ·  Est. ~{est_market} market / ~{est_internal} internal signals")
```

### Anti-Patterns to Avoid

- **Importing asyncpraw in Streamlit process**: Streamlit uses a threading model incompatible with asyncpraw's event loop. The FastAPI backend is the only place asyncpraw is created. Never import asyncpraw in `dashboard/` modules.
- **Calling `Analyzer.analyze()` directly from Streamlit**: Phase 8 will implement this, but even then it would block the Streamlit thread and prevent stage log updates. Always route through the FastAPI SSE endpoint.
- **Storing AnalysisResult as Python objects in session_state across reruns**: Serialize to dict/JSON for history storage and rehydration to avoid state loss across page refreshes.
- **Using `use_container_width=True` with st.plotly_chart**: Deprecated in 1.32. Use `width="stretch"`.
- **Blocking the Streamlit thread during SSE consumption**: The `httpx.stream()` call is synchronous and blocks until the stream ends — this is acceptable in Streamlit (it holds the script run) but must complete before any further UI rendering. Do not attempt to update widgets outside the placeholder during streaming.

---

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| SSE server protocol | Custom `StreamingResponse` with manual `data:` formatting | `sse-starlette.EventSourceResponse` + `fastapi.sse.ServerSentEvent` | Handles keep-alives, connection close, W3C compliance |
| SSE client parsing | Manual line parsing of `data:` fields | `httpx.stream()` + manual `data:` prefix strip (httpx-sse is optional; plain httpx works) | httpx handles chunked transfer; simple prefix stripping is sufficient for our JSON events |
| Plotly figure serialization | Custom chart storage format | `fig.to_dict()` (Phase 6 already uses this) + `go.Figure(dict)` | Plotly's own round-trip format, guaranteed stable |
| Analysis history storage | In-memory list, pickle, or JSON files | SQLite with aiosqlite/sqlite3 | Durable, queryable, aligns with existing pattern (identity.db, fetch_cache.db) |
| Asyncpraw event loop management | `asyncio.run()` inside Streamlit | FastAPI lifespan context manager + `asyncio.create_task` | FastAPI's lifespan owns the event loop; asyncpraw must be created and closed there |
| Multi-process launch | Shell scripts or Makefile | `subprocess.Popen` in `__main__.py` with signal handlers | Cross-platform, no external tooling needed, testable |

---

## Common Pitfalls

### Pitfall 1: asyncpraw Event Loop Conflict
**What goes wrong:** Importing asyncpraw or calling any async code in the Streamlit process raises `RuntimeError: This event loop is already running` or `RuntimeError: There is no current event loop in thread 'ScriptRunner.scriptThread'`.
**Why it happens:** Streamlit runs each script execution in a thread, not in the main asyncio event loop. asyncpraw creates coroutines that require an event loop.
**How to avoid:** NEVER import asyncpraw in any `dashboard/` module. The FastAPI backend owns asyncpraw. The `backend/server.py` creates the asyncpraw Reddit client in the lifespan context manager, which runs in uvicorn's event loop.
**Warning signs:** Any `import asyncpraw` appearing in dashboard code; any `asyncio.run()` call in Streamlit scripts.

### Pitfall 2: st.file_uploader State Reset on Rerun
**What goes wrong:** Uploading files and then clicking a button clears the file_uploader widget (Streamlit reruns wipe widget state unless stored in session_state).
**Why it happens:** Streamlit reruns the entire script on every interaction. File uploader state is not automatically persisted between reruns.
**How to avoid:** Process each uploaded file immediately when it appears (in the same script run). Store ingestion results (doc_id, filename, status) in `st.session_state["ingested_files"]` so the file list persists across reruns. Do not rely on the uploader widget's value persisting.
**Warning signs:** Users report that the file list disappears after clicking other buttons.

### Pitfall 3: ChromaDB + SQLite Singleton Connections Across Processes
**What goes wrong:** The Streamlit process and FastAPI process both try to use the same SQLite singleton connection (identity.db, fetch_cache.db, analysis_history.db). SQLite WAL mode handles concurrent readers, but the singleton pattern in `identity/store.py` caches a connection per-process — this is safe since they are separate processes (not threads).
**Why it happens:** Could be a concern if someone accidentally spawns both in the same process.
**How to avoid:** Both processes start independently via subprocess.Popen. Each process initializes its own connection singleton. This is the correct architecture — document it clearly.
**Warning signs:** SQLite "database is locked" errors in logs.

### Pitfall 4: SSE Stream Not Flushing Through Proxy/Nginx
**What goes wrong:** In production behind nginx, SSE events are buffered and the stage log doesn't update in real time.
**Why it happens:** nginx's default buffering delays SSE delivery.
**How to avoid:** sse-starlette sets the correct `Cache-Control: no-cache` and `X-Accel-Buffering: no` headers automatically. For dev (direct uvicorn), this is not an issue.
**Warning signs:** Stage log only updates at the end of the analysis run in production.

### Pitfall 5: Streamlit Blocking Thread During Long SSE Stream
**What goes wrong:** The httpx.stream() call for analysis (which may take 30–90 seconds) blocks the Streamlit script thread. No other UI interactions work during this time.
**Why it happens:** Streamlit's execution model is single-threaded per session. This is expected and acceptable — the stage log updates within the stream loop.
**How to avoid:** Display a clear "analysis running" banner. Disable the submit button via `st.session_state["analysis_running"] = True`. After stream completes, set to False and rerun. Do NOT attempt to spin up background threads from Streamlit to work around this — it creates session isolation problems.
**Warning signs:** Users clicking "Run Analysis" multiple times because UI appears frozen.

### Pitfall 6: `st.plotly_chart` use_container_width Deprecation
**What goes wrong:** `st.plotly_chart(fig, use_container_width=True)` shows a deprecation warning in Streamlit 1.32.
**Why it happens:** `use_container_width` was deprecated in favor of the `width` parameter.
**How to avoid:** Use `st.plotly_chart(fig, width="stretch")` exclusively.
**Warning signs:** Deprecation warnings in the Streamlit terminal output.

### Pitfall 7: Analysis History result_json Size
**What goes wrong:** Storing the full AnalysisResult as JSON in SQLite bloats the database if charts contain large figure dicts.
**Why it happens:** `ChartSpec.data` is a full Plotly figure dict which can be 10–50KB per chart.
**How to avoid:** Store the full serialized result anyway for v1 (correctness over optimization). Add a `VACUUM` note in the history DB module. For v2, consider storing charts separately or truncating.
**Warning signs:** `data/analysis_history.db` growing unexpectedly large.

---

## Code Examples

Verified patterns from official sources:

### FastAPI SSE — Official Pattern (FastAPI docs, March 2026)
```python
# Source: https://fastapi.tiangolo.com/tutorial/server-sent-events/
from collections.abc import AsyncIterable
from fastapi import FastAPI
from fastapi.sse import EventSourceResponse, ServerSentEvent

app = FastAPI()

@app.get("/items/stream", response_class=EventSourceResponse)
async def stream_items() -> AsyncIterable[ServerSentEvent]:
    for item in items:
        yield ServerSentEvent(data=item, event="item_update", id=str(i))
```

### sse-starlette EventSourceResponse (PyPI, version 3.1.1 installed)
```python
# Source: https://pypi.org/project/sse-starlette/
from sse_starlette import EventSourceResponse  # alternative import path

async def generate_events():
    for i in range(10):
        yield {"data": f"Event {i}"}
        await asyncio.sleep(1)

@app.get("/events")
async def sse_endpoint():
    return EventSourceResponse(generate_events())
```

### Streamlit File Uploader — Save to Disk
```python
# Source: https://docs.streamlit.io/develop/api-reference/widgets/st.file_uploader
# UploadedFile is a subclass of BytesIO
uploaded_file = st.file_uploader("Choose a file")
if uploaded_file is not None:
    bytes_data = uploaded_file.getvalue()  # returns bytes
    # OR: use as file-like object directly
```

### Streamlit st.plotly_chart (Streamlit docs, current)
```python
# Source: https://docs.streamlit.io/develop/api-reference/charts/st.plotly_chart
# Accepts: plotly.graph_objs.Figure, dict, or list
import plotly.graph_objects as go
fig = go.Figure(data=[go.Bar(y=[2, 3, 1])])
st.plotly_chart(fig, width="stretch")  # use_container_width deprecated

# Phase 6 contract reconstruction:
fig = go.Figure(chart_spec.data)  # chart_spec.data = fig.to_dict() from Phase 6
st.plotly_chart(fig, width="stretch")
```

### FastAPI Lifespan for asyncpraw
```python
# Source: https://fastapi.tiangolo.com/advanced/events/ pattern
from contextlib import asynccontextmanager

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: create asyncpraw in the FastAPI event loop
    app.state.reddit = asyncpraw.Reddit(
        client_id=..., client_secret=..., user_agent="market-analyzer/1.0"
    )
    yield
    # Shutdown
    await app.state.reddit.close()

app = FastAPI(lifespan=lifespan)
```

### Session State Pattern for Analysis Running Flag
```python
# Prevent double-submit during SSE stream consumption
if "analysis_running" not in st.session_state:
    st.session_state["analysis_running"] = False

submit_disabled = st.session_state["analysis_running"]
if st.button("Run Analysis", disabled=submit_disabled):
    st.session_state["analysis_running"] = True
    st.rerun()

if st.session_state["analysis_running"]:
    stage_placeholder = st.empty()
    try:
        result = stream_analysis(question, blend_ratio / 100.0, stage_placeholder)
        st.session_state["last_result"] = result
    finally:
        st.session_state["analysis_running"] = False
    st.rerun()
```

---

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| `use_container_width=True` in st.plotly_chart | `width="stretch"` parameter | Streamlit ~1.30 | Deprecation warning if old form used; behavior same |
| `st.experimental_rerun()` | `st.rerun()` | Streamlit 1.27 | Old form raises AttributeError in 1.32 |
| `asynccontextmanager` startup/shutdown events | FastAPI `lifespan` parameter | FastAPI 0.93 | `@app.on_event("startup")` deprecated |
| sse-starlette imported as `sse_starlette.EventSourceResponse` | Also available as `fastapi.sse.EventSourceResponse` in FastAPI 0.109+ | FastAPI 0.109 | Either import path works; prefer fastapi.sse for cleaner deps |

**Deprecated/outdated:**
- `@app.on_event("startup")` / `@app.on_event("shutdown")`: replaced by `lifespan` context manager in FastAPI 0.93+. Do not use in new code.
- `st.experimental_rerun()`: removed; use `st.rerun()`.
- `use_container_width` in `st.plotly_chart`: deprecated; use `width="stretch"`.

---

## Open Questions

1. **Reddit credentials for FastAPI lifespan**
   - What we know: asyncpraw.Reddit requires `client_id`, `client_secret`, `user_agent`. Phase 4 established constructor injection pattern — the Reddit client is passed in, not created inside the fetcher.
   - What's unclear: Where do the Reddit credentials come from in the FastAPI context? `data/config.json` currently only has LLM config. Either we read Reddit creds from environment variables (REDDIT_CLIENT_ID, REDDIT_CLIENT_SECRET) or extend config.json.
   - Recommendation: Read from environment variables matching Phase 4's existing pattern. The planner should specify env var names in 07-01.

2. **FastAPI backend URL configuration**
   - What we know: Streamlit hardcodes `http://127.0.0.1:8001` as backend URL.
   - What's unclear: Should this be configurable (env var, config.json) or hardcoded for v1?
   - Recommendation: Hardcode for v1; add `BACKEND_PORT` constant in `__main__.py`. Address in Phase 8 if needed.

3. **Analysis history serialization of AnalysisResult**
   - What we know: AnalysisResult is a dataclass, not a Pydantic model. `dataclasses.asdict()` works but loses type information. ChartSpec.data is already a dict.
   - What's unclear: Do FetchStatus enum values serialize cleanly through `dataclasses.asdict()` + `json.dumps`?
   - Recommendation: Use `dataclasses.asdict()` with a custom `default=lambda o: o.value if isinstance(o, Enum) else str(o)` in `json.dumps`. Test in Wave 0.

---

## Validation Architecture

> nyquist_validation is enabled in .planning/config.json.

### Test Framework

| Property | Value |
|----------|-------|
| Framework | pytest 2024 (version from dev deps) |
| Config file | pyproject.toml `[tool.pytest.ini_options]` |
| Quick run command | `pytest tests/test_dashboard.py -x` |
| Full suite command | `pytest tests/ -x` |

### Phase Requirements → Test Map

| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| DASH-01 | `__main__.py` launches uvicorn subprocess on port 8001 | unit (mock Popen) | `pytest tests/test_dashboard_launch.py -x` | ❌ Wave 0 |
| DASH-02 | `_translate_error()` maps IngestStatus.FAILURE errors to plain-language strings | unit | `pytest tests/test_dashboard_upload.py -x` | ❌ Wave 0 |
| DASH-02 | Per-file ingest loop calls `ingest()` and captures IngestResult | unit (mock ingest) | `pytest tests/test_dashboard_upload.py::test_per_file_ingest -x` | ❌ Wave 0 |
| DASH-03 | Blend ratio slider preview calculation: est_market + est_internal == k | unit (pure math) | `pytest tests/test_dashboard_blend.py -x` | ❌ Wave 0 |
| DASH-04 | Identity panel: `get_active()` → display; edited fields → `approve_identity()` | unit (mock store) | `pytest tests/test_dashboard_identity.py -x` | ❌ Wave 0 |
| DASH-05 | `go.Figure(chart_spec.data)` roundtrip: bar/line/scatter chart types | unit | `pytest tests/test_dashboard_report.py::test_plotly_roundtrip -x` | ❌ Wave 0 |
| DASH-05 | `history_db.save_analysis()` + `list_analyses()` + `get_analysis()` + `delete_analysis()` | unit (tmp SQLite) | `pytest tests/test_history_db.py -x` | ❌ Wave 0 |
| DASH-05 | `_render_stage_log()` renders correct symbols for each status | unit (pure function) | `pytest tests/test_sse_client.py::test_render_stage_log -x` | ❌ Wave 0 |

**Note:** Streamlit UI widgets cannot be unit tested directly without the full Streamlit runtime. Tests focus on the logic layer (history_db, sse_client, error translation, blend math) and the FastAPI backend routes (via FastAPI TestClient). The full UI is validated manually during `/gsd:verify-work`.

### FastAPI Backend Tests (via TestClient)
```python
# pytest-anyio or httpx TestClient pattern
from fastapi.testclient import TestClient
from business_generator.backend.server import app

client = TestClient(app)

def test_analyze_endpoint_rejects_empty_question():
    response = client.post("/analyze", json={"question": "", "blend_ratio": 0.5})
    assert response.status_code == 422
```

### Sampling Rate

- **Per task commit:** `pytest tests/test_history_db.py tests/test_sse_client.py tests/test_dashboard_upload.py -x`
- **Per wave merge:** `pytest tests/ -x`
- **Phase gate:** Full suite green before `/gsd:verify-work`

### Wave 0 Gaps

- [ ] `tests/test_dashboard_launch.py` — covers DASH-01 (__main__.py subprocess launch)
- [ ] `tests/test_dashboard_upload.py` — covers DASH-02 (per-file ingest, error translation)
- [ ] `tests/test_dashboard_blend.py` — covers DASH-03 (blend preview math)
- [ ] `tests/test_dashboard_identity.py` — covers DASH-04 (identity panel CRUD)
- [ ] `tests/test_dashboard_report.py` — covers DASH-05 (Plotly roundtrip, warnings rendering)
- [ ] `tests/test_history_db.py` — covers DASH-05 (SQLite history CRUD)
- [ ] `tests/test_sse_client.py` — covers stage log rendering, SSE event parsing
- [ ] `src/business_generator/dashboard/__init__.py` — new package init
- [ ] `src/business_generator/backend/__init__.py` — new package init

---

## Sources

### Primary (HIGH confidence)

- FastAPI official docs — Server-Sent Events: https://fastapi.tiangolo.com/tutorial/server-sent-events/
- Streamlit official docs — st.plotly_chart: https://docs.streamlit.io/develop/api-reference/charts/st.plotly_chart
- Streamlit official docs — st.file_uploader: https://docs.streamlit.io/develop/api-reference/widgets/st.file_uploader
- Streamlit official docs — Status elements: https://docs.streamlit.io/develop/api-reference/status
- PyPI sse-starlette 3.3.2 (installed: 3.1.1): https://pypi.org/project/sse-starlette/
- Project codebase — all existing module APIs verified by direct file reads

### Secondary (MEDIUM confidence)

- WebSearch: Streamlit + FastAPI + SSE integration pattern (subprocess.Popen launcher, httpx.stream consumer)
- WebSearch: asyncpraw + FastAPI lifespan event loop pattern (aligns with Phase 4 decision already locked)
- WebSearch: st.file_uploader tempfile pattern (standard community approach, confirmed by official docs)

### Tertiary (LOW confidence)

- None — all critical claims verified against official sources or existing codebase

---

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH — all packages already installed, versions verified via pip show
- Architecture patterns: HIGH — verified against official FastAPI docs, Streamlit docs, existing codebase contracts
- Pitfalls: HIGH — asyncpraw event loop conflict is a locked Phase 4 decision; st.plotly_chart deprecation verified against official docs
- SQLite history schema: HIGH — follows exact same pattern as existing identity.db and fetch_cache.db in this project

**Research date:** 2026-03-15
**Valid until:** 2026-04-15 (Streamlit and FastAPI release frequently; verify st.plotly_chart `width` parameter if upgrading beyond 1.32)
