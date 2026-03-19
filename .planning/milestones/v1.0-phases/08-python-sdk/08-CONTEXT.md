# Phase 8: Python SDK - Context

**Gathered:** 2026-03-16
**Status:** Ready for planning

<domain>
## Phase Boundary

Package the existing pipeline as an installable Python SDK: finalize pyproject.toml, implement `Analyzer.analyze()` (the Phase 3 stub), add `AsyncAnalyzer`, expose clean top-level imports, write Jupyter notebook examples, and set up a tag-triggered PyPI release workflow. No new pipeline logic — this phase wires the existing orchestrator behind the public API contract locked in Phase 3.

</domain>

<decisions>
## Implementation Decisions

### Package name
- PyPI name stays `business-generator` (current pyproject.toml value) — no rename
- Import path stays `business_generator` — no src renames needed
- Update ROADMAP.md success criteria wording from `market-trend-analyzer` to `business-generator`
- Top-level convenience import: `from business_generator import Analyzer` (re-exported via `src/business_generator/__init__.py`)

### SDK surface — analysis-only (Phase 3 contract unchanged)
- `Analyzer` has exactly one analysis method: `analyze(question: str) -> AnalysisResult`
- No `ingest()`, `set_blend()`, or identity methods on `Analyzer`
- `blend_ratio` is a constructor arg only — no `set_blend()` mutator; create a new `Analyzer` instance to change blend ratio
- Ingestion exposed separately: `from business_generator.ingestion import ingest`
- Identity management exposed separately: `from business_generator.identity import get_identity, approve_identity`

### Sync / async API
- `Analyzer.analyze()` is **synchronous** — wraps async internals using `asyncio.run()` (or `loop.run_until_complete()` fallback)
- Jupyter compatibility: detect running event loop and apply `nest_asyncio` automatically inside `analyze()` so Jupyter users don't need extra setup — `result = az.analyze('...')` just works
- No progress callback — `analyze()` blocks silently until `AnalysisResult` is returned
- `AsyncAnalyzer` class exported as opt-in for users running their own event loop: `async def analyze(question) -> AnalysisResult`
- Both exported at top level: `from business_generator import Analyzer, AsyncAnalyzer`

### Distribution
- Target: actual PyPI publish via `pip install business-generator`
- Release mechanism: tag-triggered GitHub Actions workflow (`git tag v0.1.0` → CI builds wheel → `twine upload` to PyPI via `PYPI_TOKEN` secret)
- Phase 8 delivers: finalized `pyproject.toml`, `.github/workflows/release.yml`, locally verified build (`python -m build` passes)
- Phase 8 does NOT execute the first publish — publishing is a manual step after the phase completes (developer controls when v0.1.0 goes live)

### Claude's Discretion
- `nest_asyncio` detection implementation (import guard, whether it's a dev dependency or optional)
- Exact `__init__.py` re-export list (what else beyond `Analyzer` and `AsyncAnalyzer` to surface)
- Jupyter notebook example questions and company data used
- `AsyncAnalyzer` implementation approach (subclass vs separate class vs single class with protocol)
- `release.yml` exact trigger (on tag push `v*` or on GitHub Release creation)
- Whether `nest_asyncio` is added as a runtime dependency or optional extra

</decisions>

<specifics>
## Specific Ideas

- The 5-line hello-world target from ROADMAP:
  ```python
  from business_generator import Analyzer
  from business_generator.ingestion import ingest

  ingest('docs/annual_report.pdf')
  az = Analyzer(provider='openai', api_key='sk-...', model='gpt-4o')
  result = az.analyze('Should we expand to SEA?')
  print(result.narrative)
  ```
- `Analyzer` construction with `blend_ratio` for the advanced notebook:
  ```python
  az70 = Analyzer(..., blend_ratio=0.7)   # 70% market
  az30 = Analyzer(..., blend_ratio=0.3)   # 30% market
  ```
- STATE.md blocker to address: "Ollama end-to-end flow (local embedding + local LLM) has not been validated in this stack combination" — Phase 8 must add an integration test that runs the full `ingest → fetch → blend → report` loop with Ollama

</specifics>

<code_context>
## Existing Code Insights

### Reusable Assets
- `src/business_generator/analyzer.py` — `Analyzer` stub with locked constructor and `analyze()` raising `NotImplementedError`. Phase 8 fills the body without changing signatures.
- `src/business_generator/backend/pipeline_runner.py` — `run_pipeline()` async generator that drives the full `fetch → ingest → blend → report` pipeline. `Analyzer.analyze()` will call this (or its underlying steps) directly.
- `src/business_generator/report/__init__.py` — `generate_report()` facade — the final step in the pipeline that `analyze()` calls.
- `src/business_generator/retrieval/query.py` — `query_fused()` wires blend ratio into retrieval — called by `analyze()` with `self._config['blend_ratio']`.
- `pyproject.toml` — already uses hatchling build backend; `[tool.hatch.build.targets.wheel]` already set; only needs version pinning, classifiers, and PyPI metadata additions.

### Established Patterns
- `@dataclass` result types with `.warnings: list[str]` — `AnalysisResult`, `SourceRef`, `ChartSpec` already follow this
- Fail-fast at construction with `ConfigError` — already implemented in `Analyzer.__init__`
- No business logic on the public surface — `Analyzer` should remain a thin wrapper that delegates to `pipeline_runner` or report layer

### Integration Points
- `Analyzer.analyze()` → `pipeline_runner.run_pipeline()` (or direct calls to retrieval + report layers) — needs asyncio bridge
- `from business_generator import Analyzer` → requires `src/business_generator/__init__.py` to re-export `Analyzer`, `AsyncAnalyzer`, `AnalysisResult`, `SourceRef`, `ChartSpec`
- `pyproject.toml` needs: `[project.urls]` for PyPI metadata, version classifiers, and `[project.license]` = Apache 2.0
- `.github/workflows/release.yml` — new file; builds with `python -m build`, publishes with `twine upload` using `PYPI_TOKEN` secret on tag push

</code_context>

<deferred>
## Deferred Ideas

None — discussion stayed within phase scope.

</deferred>

---

*Phase: 08-python-sdk*
*Context gathered: 2026-03-16*
