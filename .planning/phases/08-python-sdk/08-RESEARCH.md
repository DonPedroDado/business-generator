# Phase 8: Python SDK - Research

**Researched:** 2026-03-16
**Domain:** Python packaging, asyncio bridge, Jupyter compatibility, PyPI release automation
**Confidence:** HIGH

---

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions
- Package name stays `business-generator` (pyproject.toml stays as-is); update ROADMAP.md wording only
- Import path stays `business_generator` — no src renames needed
- Top-level convenience import: `from business_generator import Analyzer` via `src/business_generator/__init__.py` re-export
- `Analyzer` has exactly one analysis method: `analyze(question: str) -> AnalysisResult`
- No `ingest()`, `set_blend()`, or identity methods on `Analyzer`
- `blend_ratio` is a constructor arg only — no `set_blend()` mutator; create a new `Analyzer` instance to change blend ratio
- Ingestion exposed separately: `from business_generator.ingestion import ingest`
- Identity management exposed separately: `from business_generator.identity import get_identity, approve_identity`
- `Analyzer.analyze()` is **synchronous** — wraps async internals using `asyncio.run()` (or `loop.run_until_complete()` fallback)
- Jupyter compatibility: detect running event loop and apply `nest_asyncio` automatically inside `analyze()` — `result = az.analyze('...')` just works
- No progress callback — `analyze()` blocks silently until `AnalysisResult` is returned
- `AsyncAnalyzer` class exported as opt-in for users running their own event loop: `async def analyze(question) -> AnalysisResult`
- Both exported at top level: `from business_generator import Analyzer, AsyncAnalyzer`
- Target: actual PyPI publish via `pip install business-generator`
- Release mechanism: tag-triggered GitHub Actions workflow (`git tag v0.1.0` → CI builds wheel → publishes to PyPI)
- Phase 8 delivers: finalized `pyproject.toml`, `.github/workflows/release.yml`, locally verified build (`python -m build` passes)
- Phase 8 does NOT execute the first publish — publishing is a manual step after the phase completes

### Claude's Discretion
- `nest_asyncio` detection implementation (import guard, whether it's a dev dependency or optional)
- Exact `__init__.py` re-export list (what else beyond `Analyzer` and `AsyncAnalyzer` to surface)
- Jupyter notebook example questions and company data used
- `AsyncAnalyzer` implementation approach (subclass vs separate class vs single class with protocol)
- `release.yml` exact trigger (on tag push `v*` or on GitHub Release creation)
- Whether `nest_asyncio` is added as a runtime dependency or optional extra

### Deferred Ideas (OUT OF SCOPE)
None — discussion stayed within phase scope.
</user_constraints>

---

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|-----------------|
| SDK-01 | Developer can install the tool as a Python package via pip | pyproject.toml is already hatchling-backed and pip-installable locally; needs PyPI classifiers, `[project.urls]`, license field, and `python -m build` validation |
| SDK-02 | SDK exposes a structured result object (not raw strings) for analysis queries, enabling downstream programmatic use | `AnalysisResult` dataclass already exists in `analyzer.py`; Phase 8 fills `analyze()` body to return it; `__init__.py` re-export makes it importable from top level |
| SDK-04 | Developer can run the full analysis pipeline programmatically (ingest → fetch → blend → report) | `pipeline_runner.run_pipeline()` is the existing async generator; `Analyzer.analyze()` will drive it via asyncio bridge; `ingest` exposed separately from `business_generator.ingestion` |
</phase_requirements>

---

## Summary

Phase 8 is a wiring and packaging phase — no new pipeline logic is created. The three deliverables are: (1) fill `Analyzer.analyze()` body by driving the existing `pipeline_runner.run_pipeline()` through an asyncio bridge with nest_asyncio Jupyter support; (2) add `AsyncAnalyzer` opt-in class; (3) finalize `pyproject.toml` for PyPI and write the tag-triggered `release.yml` GitHub Actions workflow. The existing test suite (206 passing) and the Phase 3 contract tests in `test_analyzer_contract.py` form the baseline — Phase 8 must flip `test_analyze_raises_not_implemented` from an expected pass to a working implementation.

The critical technical challenge is the asyncio bridge. `pipeline_runner.run_pipeline()` is an `async def` generator that yields stage events. `Analyzer.analyze()` must consume all yields synchronously and return the final `AnalysisResult` payload. The nest_asyncio approach is the correct solution for Jupyter compatibility: detect a running loop via `asyncio.get_event_loop().is_running()`, apply `nest_asyncio.apply()` once if needed, then call `asyncio.run()` or `loop.run_until_complete()`.

The Ollama end-to-end integration test is a logged blocker in STATE.md. Phase 8 must add a test that proves the full `ingest → fetch → blend → report` pipeline works with a local Ollama instance. The pattern is already established in `test_integration_providers.py` (imperative `pytest.skip()` inside body, `OLLAMA_ENABLED` env var guard).

**Primary recommendation:** Implement `Analyzer.analyze()` by running `pipeline_runner.run_pipeline()` as an async generator inside an asyncio bridge, consuming all stage events, and extracting the `AnalysisResult` from the final `done` event payload — no reimplementation of pipeline logic needed.

---

## Standard Stack

### Core (already in pyproject.toml)
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| hatchling | current | Build backend for pyproject.toml | Already in use; most common pure-Python build backend |
| python-build | 1.4.0 (detected) | `python -m build` creates sdist + wheel | Official PyPA build tool |
| nest_asyncio | latest (~1.6.0) | Patch asyncio to allow nested event loops in Jupyter | Standard solution for sync wrapper in notebook environments |
| twine | latest | Upload distributions to PyPI (fallback if not using Trusted Publishing) | Standard PyPI upload tool |

### Supporting
| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| pypa/gh-action-pypi-publish | release/v1 | GitHub Action for OIDC-based Trusted Publishing | In `release.yml` instead of `PYPI_TOKEN` secret — preferred modern approach |
| nbformat / nbconvert | current | Validate Jupyter notebook syntax | Only needed if adding CI notebook smoke test |

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| `nest_asyncio` as runtime dep | `nest_asyncio` as optional extra | Runtime dep: simpler install, always available; optional extra: smaller install surface but users must remember `[jupyter]` extra. Given Jupyter is a primary use case, runtime dep is better |
| `pypa/gh-action-pypi-publish` Trusted Publishing | `twine upload` with `PYPI_TOKEN` secret | Trusted Publishing is more secure (no long-lived token), preferred by PyPI docs. PYPI_TOKEN is simpler if the project already has it configured. Either works — Trusted Publishing recommended |
| Subclass `AsyncAnalyzer(Analyzer)` | Separate `AsyncAnalyzer` class | Subclass reuses `__init__` and config validation; separate class is more explicit. Subclass is simpler — override only `analyze()` as `async def` |

**Installation for Phase 8:**
```bash
uv add nest_asyncio
# Build tools (dev only)
uv add --dev build twine
```

---

## Architecture Patterns

### Recommended Project Structure (additions only)
```
src/business_generator/
├── __init__.py              # ADD: re-export Analyzer, AsyncAnalyzer, AnalysisResult, SourceRef, ChartSpec
├── analyzer.py              # FILL: analyze() body + AsyncAnalyzer class
examples/
├── hello_world.ipynb        # NEW: 5-line ingest + analyze notebook
├── advanced_blend.ipynb     # NEW: blend_ratio comparison notebook
.github/
└── workflows/
    └── release.yml          # NEW: tag-triggered PyPI release
```

### Pattern 1: Sync Wrapper with nest_asyncio Detection

**What:** `Analyzer.analyze()` detects whether an event loop is already running (Jupyter context) and applies `nest_asyncio` exactly once before calling `asyncio.run()`.

**When to use:** Default path for all `Analyzer.analyze()` calls.

**Example:**
```python
# Source: nest_asyncio PyPI docs + asyncio stdlib
import asyncio

def analyze(self, question: str) -> AnalysisResult:
    try:
        loop = asyncio.get_event_loop()
        if loop.is_running():
            # Jupyter / IPython context — patch once
            import nest_asyncio
            nest_asyncio.apply()
        return asyncio.run(self._run_pipeline(question))
    except RuntimeError:
        # No event loop yet (standard script context) — asyncio.run() handles it
        return asyncio.run(self._run_pipeline(question))
```

### Pattern 2: Consuming pipeline_runner as an Async Generator

**What:** `_run_pipeline()` (private async method) drives `run_pipeline()` async generator, consumes all stage events, and returns the `AnalysisResult` from the terminal `done` event.

**When to use:** Inside the sync/async bridge — this is the core implementation pattern.

**Example:**
```python
# Source: existing pipeline_runner.py stage event contract
async def _run_pipeline(self, question: str) -> AnalysisResult:
    import json
    from business_generator.backend.pipeline_runner import run_pipeline

    # Build a minimal request-like object that run_pipeline expects
    class _Request:
        def __init__(self, question, blend_ratio):
            self.question = question
            self.blend_ratio = blend_ratio

    request = _Request(question, self._config["blend_ratio"])
    reddit_client = None  # SDK has no asyncpraw lifecycle — fetcher degrades gracefully

    final_payload = None
    async for event_json in run_pipeline(request, reddit_client):
        event = json.loads(event_json)
        if event["stage"] == "done" and event["status"] == "done":
            final_payload = event["payload"]
        if event["stage"] == "error":
            raise RuntimeError(event["message"])

    if final_payload is None:
        raise RuntimeError("Pipeline completed without a result payload")

    return _deserialize_result(final_payload)
```

**Key insight:** `run_pipeline()` already handles per-source fault tolerance and yields a terminal `done` event with the `AnalysisResult` serialized as a dict. The SDK wrapper only needs to collect events and deserialize the final payload.

### Pattern 3: AsyncAnalyzer as Subclass

**What:** `AsyncAnalyzer` subclasses `Analyzer`, inherits the validated `__init__`, and overrides `analyze()` as `async def`.

**When to use:** Users running their own event loop (FastAPI handlers, async scripts).

**Example:**
```python
class AsyncAnalyzer(Analyzer):
    """Async variant of Analyzer for users with an existing event loop."""

    async def analyze(self, question: str) -> AnalysisResult:
        return await self._run_pipeline(question)
```

### Pattern 4: __init__.py Re-exports

**What:** `src/business_generator/__init__.py` re-exports the public SDK surface so `from business_generator import X` works.

**Example:**
```python
# src/business_generator/__init__.py
__version__ = "0.1.0"

from business_generator.analyzer import (  # noqa: E402
    Analyzer,
    AsyncAnalyzer,
    AnalysisResult,
    SourceRef,
    ChartSpec,
)
from business_generator.config_loader import ConfigError  # noqa: E402

__all__ = [
    "Analyzer",
    "AsyncAnalyzer",
    "AnalysisResult",
    "SourceRef",
    "ChartSpec",
    "ConfigError",
    "__version__",
]
```

### Pattern 5: tag-triggered GitHub Actions release.yml

**What:** Workflow triggers on `v*` tag push, builds wheel + sdist, publishes via Trusted Publishing (OIDC).

**Example:**
```yaml
# .github/workflows/release.yml
name: Publish to PyPI

on:
  push:
    tags:
      - "v*"

jobs:
  build:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.11"
      - run: pip install build
      - run: python -m build
      - uses: actions/upload-artifact@v4
        with:
          name: dist
          path: dist/

  publish:
    needs: build
    runs-on: ubuntu-latest
    environment: pypi
    permissions:
      id-token: write
    steps:
      - uses: actions/download-artifact@v4
        with:
          name: dist
          path: dist/
      - uses: pypa/gh-action-pypi-publish@release/v1
```

**Note on Trusted Publishing vs PYPI_TOKEN:** CONTEXT.md mentions `PYPI_TOKEN` secret. Both work. Trusted Publishing is the current PyPI recommendation (no long-lived token) and requires a one-time PyPI project configuration. If the developer prefers `PYPI_TOKEN` for simplicity, replace the `permissions` block and `pypa/gh-action-pypi-publish` step with `twine upload dist/* --username __token__ --password ${{ secrets.PYPI_TOKEN }}`.

### Anti-Patterns to Avoid
- **Re-implementing pipeline logic in `analyze()`:** The full pipeline already exists in `pipeline_runner.run_pipeline()`. Do not inline fetch/blend/report steps — delegate entirely.
- **Calling `asyncio.run()` without checking for a running loop:** Raises `RuntimeError: This event loop is already running` in Jupyter. Always detect first.
- **Applying `nest_asyncio.apply()` in module scope:** Apply inside `analyze()` only — applying at import time has global side effects that may surprise library users who don't use Jupyter.
- **Passing `reddit_client` as a real asyncpraw instance from Analyzer:** The SDK has no async lifespan manager. Pass `None` — `RedditFetcher` degrades gracefully per Phase 04-04 fault tolerance pattern.
- **Mutating `AnalysisResult` from pipeline's dict payload:** Use a `_deserialize_result()` helper that reconstructs the dataclass from the JSON-safe dict rather than relying on `dataclasses.asdict()` directly (already serialized with enum value strings).

---

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Nested event loop in Jupyter | Custom event loop detection | `nest_asyncio` | Handles multiple edge cases across IPython versions, tornado, gevent contexts |
| PyPI upload with secrets | Manual `requests` upload | `pypa/gh-action-pypi-publish` | Handles artifact attestation, OIDC token exchange, retry logic |
| Wheel/sdist creation | Manual zip construction | `python -m build` | Handles PEP 517/518 protocol, src layout, RECORD file generation |
| Async generator consumption | Custom async runner | `asyncio.run()` + generator loop | stdlib handles event loop lifecycle correctly |
| AnalysisResult deserialization from dict | Custom JSON parser | `dataclasses` reconstruction with field mapping | `_serialize_result()` already defines the schema; reverse it cleanly |

**Key insight:** The entire pipeline is implemented. The SDK surface is a thin adapter layer. Any code that reimplements business logic belongs in an earlier phase — Phase 8 code should be short.

---

## Common Pitfalls

### Pitfall 1: asyncio.run() Inside an Already-Running Loop
**What goes wrong:** `analyze()` called from Jupyter cell raises `RuntimeError: This event loop is already running` even though `asyncio.run()` is the standard approach for sync wrappers.
**Why it happens:** Jupyter runs its own event loop via IPython/tornado. `asyncio.run()` creates a NEW loop and fails if one exists.
**How to avoid:** Check `asyncio.get_event_loop().is_running()` before `asyncio.run()`. If `True`, apply `nest_asyncio` first.
**Warning signs:** `RuntimeError: This event loop is already running` in user's Jupyter output.

### Pitfall 2: RedditFetcher Requires asyncpraw Client
**What goes wrong:** `run_pipeline()` passes `reddit_client` to `RedditFetcher(reddit_client)`. SDK has no asyncpraw lifecycle, so passing `None` may cause `NoneType` attribute errors inside `RedditFetcher.fetch()`.
**Why it happens:** Phase 04-04 decision: RedditFetcher uses constructor injection — asyncpraw never created inside fetcher. But it also uses duck typing (no module-level import), so `None` is passed and the fetch stage fails.
**How to avoid:** Per Phase 04-04 per-source fault tolerance: each fetch stage has its own `try/except`, yields `failed` StageEvent, and continues. Reddit will fail gracefully and the pipeline continues with 5/6 sources. Document this in SDK notes — Reddit requires asyncpraw passed from a lifespan context (dashboard use case), not from SDK.
**Warning signs:** `failed` stage event for Reddit in pipeline output — expected behavior, not a bug.

### Pitfall 3: pipeline_runner Reads LLM Config from CONFIG_PATH
**What goes wrong:** `run_pipeline()` calls `load_llm_config(CONFIG_PATH)` at runtime, loading from `data/config.json`. SDK users expect the `Analyzer` constructor config to drive the pipeline — not a config file.
**Why it happens:** `pipeline_runner.py` was built for the dashboard, which reads config from file. The SDK passes config through the `Analyzer` constructor instead.
**How to avoid:** In `_run_pipeline()`, pass `self._config` directly to `generate_report()` and `query_fused()` rather than routing through `run_pipeline()` — OR monkey-patch/inject config before calling `run_pipeline()`. Alternatively, refactor `run_pipeline()` to accept an optional config override. The cleanest approach: call the pipeline's individual steps directly (`query_fused`, `generate_report`) rather than `run_pipeline()`, since `run_pipeline()` carries the dashboard's stage-event streaming contract which the SDK doesn't need.
**Warning signs:** Pipeline uses wrong model/provider — `load_llm_config` returned disk config, not constructor config.

### Pitfall 4: AnalysisResult Deserialization from JSON Dict
**What goes wrong:** `_serialize_result()` in `pipeline_runner.py` converts `AnalysisResult` to a dict (with enum values as strings). The dict is returned in the `done` event payload. Reconstructing an `AnalysisResult` from this dict requires knowing the nested structure.
**Why it happens:** `dataclasses.asdict()` recurses and converts nested dataclasses to dicts. `SourceRef` and `ChartSpec` objects become plain dicts.
**How to avoid:** Write a `_deserialize_result(payload: dict) -> AnalysisResult` helper that rebuilds nested dataclasses from the dict. Pattern: `AnalysisResult(narrative=d["narrative"], sources=[SourceRef(**s) for s in d["sources"]], charts_data=[ChartSpec(**c) for c in d["charts_data"]], warnings=d["warnings"])`.
**Warning signs:** `analyze()` returns a plain dict instead of `AnalysisResult` — type checking will catch this.

### Pitfall 5: pyproject.toml Missing PyPI Classifiers Blocks Upload
**What goes wrong:** `python -m build` succeeds but PyPI rejects upload due to missing required metadata fields.
**Why it happens:** PyPI requires `[project.license]`, `[project.urls]`, and proper trove classifiers for a listed package.
**How to avoid:** Add before the first publish: `license = {text = "Apache-2.0"}`, `[project.urls]` with `Homepage`, `Repository`, and `[project.classifiers]` with Python version and license classifiers.
**Warning signs:** twine/pypi-publish step fails with HTTP 400 metadata error.

### Pitfall 6: nest_asyncio.apply() Called Multiple Times
**What goes wrong:** If `analyze()` is called multiple times in the same Jupyter session, `nest_asyncio.apply()` is called repeatedly. While idempotent in most versions, repeated calls produce deprecation warnings in some environments.
**Why it happens:** The loop-running check fires on every `analyze()` call.
**How to avoid:** Use a module-level sentinel `_NEST_ASYNCIO_APPLIED = False` or check `hasattr(asyncio.BaseEventLoop, '_nest_patched')` (the attribute nest_asyncio sets after apply) before calling apply again.
**Warning signs:** Repeated `DeprecationWarning: Patching asyncio is already active` in Jupyter output.

---

## Code Examples

Verified patterns from official sources and project codebase:

### Async Generator Consumption (sync wrapper)
```python
# Pattern: consume async generator in sync context
import asyncio
import json

def _collect_pipeline(async_gen_coro):
    """Run async generator to completion, return final done payload."""
    async def _inner():
        payload = None
        async for event_json in async_gen_coro:
            event = json.loads(event_json)
            if event["stage"] == "done" and event["status"] == "done":
                payload = event["payload"]
            elif event["stage"] == "error":
                raise RuntimeError(f"Pipeline error: {event['message']}")
        return payload
    return asyncio.run(_inner())
```

### nest_asyncio Detection (safe to call multiple times)
```python
# Pattern: detect Jupyter and apply nest_asyncio once per session
_NEST_APPLIED = False

def _ensure_nest_asyncio():
    global _NEST_APPLIED
    if _NEST_APPLIED:
        return
    try:
        loop = asyncio.get_event_loop()
        if loop.is_running():
            import nest_asyncio
            nest_asyncio.apply()
            _NEST_APPLIED = True
    except RuntimeError:
        pass  # No current event loop — asyncio.run() will create one
```

### AnalysisResult Deserialization
```python
# Pattern: reconstruct typed dataclass from JSON-safe dict
def _deserialize_result(payload: dict) -> AnalysisResult:
    return AnalysisResult(
        narrative=payload["narrative"],
        sources=[SourceRef(**s) for s in payload.get("sources", [])],
        charts_data=[ChartSpec(**c) for c in payload.get("charts_data", [])],
        warnings=payload.get("warnings", []),
    )
```

### pyproject.toml additions for PyPI
```toml
[project]
# Existing fields stay; add:
description = "Local-first market intelligence tool with LLM-backed analysis"
readme = "README.md"
license = {text = "Apache-2.0"}
classifiers = [
    "Programming Language :: Python :: 3",
    "Programming Language :: Python :: 3.11",
    "License :: OSI Approved :: Apache Software License",
    "Operating System :: OS Independent",
]

[project.urls]
Homepage = "https://github.com/OWNER/business-generator"
Repository = "https://github.com/OWNER/business-generator"
```

### Ollama Integration Test Pattern
```python
# Pattern: imperative skip (established in test_integration_providers.py)
@pytest.mark.integration
def test_ollama_full_pipeline_end_to_end():
    """Full ingest -> fetch -> blend -> report with Ollama."""
    if not os.getenv("OLLAMA_ENABLED"):
        pytest.skip("OLLAMA_ENABLED not set")
    try:
        httpx.get("http://localhost:11434/api/tags", timeout=2.0)
    except Exception:
        pytest.skip("Ollama not running at localhost:11434")

    az = Analyzer(
        provider="ollama",
        api_key="ollama",
        model="llama3.2",
        base_url="http://localhost:11434",
    )
    result = az.analyze("What are the strategic priorities?")
    assert isinstance(result, AnalysisResult)
    assert result.narrative  # non-empty
```

---

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| `PYPI_TOKEN` secret in GitHub Actions | Trusted Publishing via OIDC (`id-token: write`) | 2023 (PyPI adoption), 2025 (recommended default) | No long-lived token stored in repo secrets |
| `setup.py` / `setup.cfg` | `pyproject.toml` with PEP 517 backend | PEP 517/518 (2020+) | Already in use in this project |
| `asyncio.get_event_loop().run_until_complete()` | `asyncio.run()` | Python 3.7+ | `asyncio.run()` creates/closes loop; preferred for top-level callers |

**Deprecated/outdated:**
- `setup.py` publish steps: use `python -m build` + `pypa/gh-action-pypi-publish`
- `loop.run_until_complete()` as primary sync bridge: only use as fallback; `asyncio.run()` is the current idiom

---

## Critical Implementation Decision: Direct Steps vs. pipeline_runner

The most important architectural decision for Phase 8 is how `Analyzer.analyze()` calls the pipeline.

**Option A: Call `run_pipeline()` as-is**
- `run_pipeline()` reads LLM config from `CONFIG_PATH` (disk file) — conflicts with Analyzer's constructor config
- Yields streaming stage events designed for SSE/dashboard consumption
- Reddit requires a real asyncpraw client; SDK passes `None`

**Option B: Call pipeline steps directly (recommended)**
- Call `query_fused(question, alpha=blend_ratio)` then `generate_report(fused_result, question, self._config)` directly
- Bypasses `run_pipeline()`'s SSE contract and disk-config loading
- Still calls all six fetch stages via `fetch_all()` or individual fetchers
- Config flows from `self._config` — correct

**Recommendation:** Option B — call pipeline steps directly. This is a thin wrapper pattern and avoids all the dashboard-specific coupling in `run_pipeline()`. The planner should structure the `analyze()` implementation plan accordingly.

---

## Open Questions

1. **Reddit fetcher in SDK context**
   - What we know: `RedditFetcher` requires an asyncpraw client injected at construction; SDK has no lifespan context; passing `None` causes graceful failure per Phase 04-04 fault tolerance.
   - What's unclear: Does SDK documentation need to explicitly note that Reddit signal is unavailable in SDK mode? Or should SDK instantiate its own asyncpraw client?
   - Recommendation: Pass `None` and let it fail gracefully; document in docstring that Reddit requires the dashboard context. This is consistent with the per-source fault tolerance architecture.

2. **Fetch stages in SDK: full fetch_all() or skip market fetch?**
   - What we know: `Analyzer.analyze()` drives `ingest → fetch → blend → report`. Market fetch (6 sources) is expensive and requires API keys the SDK user may not have configured.
   - What's unclear: Should SDK always run all six market fetchers, or should it be configurable?
   - Recommendation: Run `fetch_all()` as-is — API keys not set means graceful degradation per established pattern. The blend ratio already handles the case where market data is empty.

3. **nest_asyncio as runtime vs optional extra**
   - What we know: `nest_asyncio` is not in pyproject.toml yet; Jupyter is a first-class use case; it is a tiny package (~10KB).
   - What's unclear: Some users may find always-present `nest_asyncio` unnecessary overhead.
   - Recommendation: Add as runtime dependency (not optional). The Jupyter use case is explicit in success criteria; making users remember `pip install business-generator[jupyter]` is friction that fails the "5-line hello world" goal.

---

## Validation Architecture

### Test Framework
| Property | Value |
|----------|-------|
| Framework | pytest with pytest-asyncio (auto mode) |
| Config file | `pyproject.toml` — `[tool.pytest.ini_options]` section |
| Quick run command | `python -m pytest tests/test_analyzer_contract.py tests/test_sdk_analyzer.py -x -q` |
| Full suite command | `python -m pytest tests/ -q` |

### Phase Requirements → Test Map

| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| SDK-01 | `pip install business-generator` installs package; `from business_generator import Analyzer` works | smoke | `python -m build && pip install dist/*.whl --dry-run` | ❌ Wave 0 |
| SDK-01 | `from business_generator import Analyzer, AsyncAnalyzer` importable at top level | unit | `python -m pytest tests/test_sdk_imports.py -x -q` | ❌ Wave 0 |
| SDK-02 | `analyze()` returns `AnalysisResult` with typed `narrative`, `sources`, `charts_data`, `warnings` | unit (mocked pipeline) | `python -m pytest tests/test_sdk_analyzer.py::test_analyze_returns_typed_result -x -q` | ❌ Wave 0 |
| SDK-02 | `AnalysisResult` is importable from `business_generator` top level | unit | `python -m pytest tests/test_sdk_imports.py -x -q` | ❌ Wave 0 |
| SDK-04 | Full pipeline runs: `ingest → analyze()` returns structured result | integration (mocked LLM) | `python -m pytest tests/test_sdk_analyzer.py::test_full_pipeline_mocked -x -q` | ❌ Wave 0 |
| SDK-04 | Ollama end-to-end (STATE.md blocker) | integration (real Ollama) | `OLLAMA_ENABLED=1 python -m pytest tests/test_sdk_integration_ollama.py -m integration -x -q` | ❌ Wave 0 |
| SDK-04 | Jupyter compat: `analyze()` works when event loop running | unit (nest_asyncio) | `python -m pytest tests/test_sdk_analyzer.py::test_analyze_in_running_loop -x -q` | ❌ Wave 0 |
| SDK-04 | `AsyncAnalyzer.analyze()` is awaitable and returns `AnalysisResult` | unit | `python -m pytest tests/test_sdk_analyzer.py::test_async_analyzer -x -q` | ❌ Wave 0 |

### Sampling Rate
- **Per task commit:** `python -m pytest tests/test_sdk_analyzer.py tests/test_analyzer_contract.py -x -q`
- **Per wave merge:** `python -m pytest tests/ -q`
- **Phase gate:** Full suite green (206+ passing) before `/gsd:verify-work`

### Wave 0 Gaps
- [ ] `tests/test_sdk_analyzer.py` — unit tests for `Analyzer.analyze()` implementation, `AsyncAnalyzer`, Jupyter compat, deserialization
- [ ] `tests/test_sdk_imports.py` — top-level import smoke tests for `__init__.py` re-exports
- [ ] `tests/test_sdk_integration_ollama.py` — Ollama end-to-end integration (addresses STATE.md blocker)
- [ ] `examples/hello_world.ipynb` — Jupyter notebook (manual verification; not automated)
- [ ] `examples/advanced_blend.ipynb` — blend ratio notebook (manual verification)

---

## Sources

### Primary (HIGH confidence)
- Existing codebase: `src/business_generator/analyzer.py` — locked constructor and `analyze()` stub
- Existing codebase: `src/business_generator/backend/pipeline_runner.py` — full async pipeline implementation
- Existing codebase: `pyproject.toml` — current packaging config (hatchling, `[tool.hatch.build.targets.wheel]`)
- Existing codebase: `tests/test_analyzer_contract.py` — Phase 3 contract tests (all 8 passing)
- Existing codebase: `tests/test_integration_providers.py` — Ollama imperative skip pattern
- [Python Packaging User Guide — GitHub Actions PyPI CI/CD](https://packaging.python.org/en/latest/guides/publishing-package-distribution-releases-using-github-actions-ci-cd-workflows/) — Trusted Publishing workflow structure
- [PyPI Trusted Publishers docs](https://docs.pypi.org/trusted-publishers/) — OIDC-based publishing

### Secondary (MEDIUM confidence)
- [nest-asyncio PyPI](https://pypi.org/project/nest-asyncio/) — usage pattern verified against project README
- [pypa/gh-action-pypi-publish GitHub](https://github.com/pypa/gh-action-pypi-publish) — `release/v1` action version

### Tertiary (LOW confidence)
- None — all findings verified against official sources or existing codebase.

---

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH — all libraries already in use or verified against official docs
- Architecture: HIGH — implementation path traced through existing codebase; no guesswork
- Pitfalls: HIGH — derived from existing decision log in STATE.md and confirmed via official docs
- Validation architecture: HIGH — test framework confirmed running (206 passing); new test files are Wave 0 gaps

**Research date:** 2026-03-16
**Valid until:** 2026-04-16 (stable domain; PyPI/packaging APIs change slowly)
