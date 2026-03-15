# Phase 3: LLM Configuration + SDK API Contract - Context

**Gathered:** 2026-03-15
**Status:** Ready for planning

<domain>
## Phase Boundary

Wire provider-agnostic LLM support for OpenAI, Anthropic, Mistral, and Ollama — extending the config schema and loading logic already bootstrapped in Phase 2. Lock the public `Analyzer` SDK contract before Phase 8 implements it. No analysis pipeline logic built here; this phase establishes the configuration layer and the SDK interface specification only.

</domain>

<decisions>
## Implementation Decisions

### SDK Analyzer contract
- Primary entry point: `analyzer.analyze(question)` — single method, returns a structured `AnalysisResult`
- Construction: `Analyzer(provider=..., api_key=..., model=...)` — explicit keyword args, no file dependency at construction time
- Blend ratio and other runtime parameters injected at construction time, not per-call
- `AnalysisResult` contains: `narrative: str`, `sources: list[SourceRef]`, `charts_data: list[ChartSpec]`
- `Analyzer` is analysis-only — ingestion is exposed via separate import (`from business_generator.ingestion import ingest`), not bundled into Analyzer
- Config validation fires at `Analyzer.__init__` — raises `ConfigError` with a clear message + example JSON before any call is made
- `Analyzer` is analysis-focused; SDK-04 full-pipeline runability is achieved by combining Analyzer with the separate ingestion import

### Config schema completeness
- Full schema: `provider`, `model`, `api_key`, `temperature`, `max_tokens`, `timeout_seconds`, `base_url`
- `base_url` required for Ollama (defaults to `http://localhost:11434`); optional for other providers (for custom endpoints)
- `temperature`, `max_tokens`, `timeout_seconds` have sensible defaults if omitted — not required fields
- No schema version field in v1 — over-engineering for a schema this simple

### Env var resolution
- Provider-matched env var wins: `provider=openai` reads `OPENAI_API_KEY`, `provider=anthropic` reads `ANTHROPIC_API_KEY`, `provider=mistral` reads `MISTRAL_API_KEY`, `provider=ollama` defaults `api_key='ollama'`
- Replaces the existing "last write wins" multi-var mapping in `identity/generator.py`
- `LLM_PROVIDER` and `LLM_MODEL` env vars still override config file values (already established in Phase 2)

### Config management
- Config setup: direct JSON file edit only — users create `data/config.json` manually from a documented example in README
- No programmatic write API (`save_config()`) in v1 — config is static setup, not runtime state
- Phase 7 dashboard can write `data/config.json` directly without a helper function

### Integration test strategy
- Provider tests: real API calls, marked `@pytest.mark.integration`, skipped unless API keys present in env
- Minimum pass bar for CONFIG-01 through CONFIG-03: identity round-trip (`generate_identity()` using the provider) — proves config-load → LiteLLM call → JSON parse → Pydantic validation chain end-to-end
- CONFIG-04 (Ollama): same round-trip, but test skips with clear message if `localhost:11434` is unreachable — no forced local dependency
- No recorded cassettes, no VCR — real calls or skip

### Claude's Discretion
- Default values for `temperature`, `max_tokens`, `timeout_seconds` when omitted from config
- Whether `SourceRef` and `ChartSpec` are dataclasses or Pydantic models (follow established project pattern — dataclass + enum)
- Exact `ConfigError` message format and the example JSON shown
- How `Analyzer` passes resolved config down to identity and (future) report layers internally
- Whether `load_llm_config()` and `validate_llm_config()` from `identity/generator.py` are promoted to a shared `config_loader.py` module or refactored in-place

</decisions>

<specifics>
## Specific Ideas

- The "provider-matched env var" fix is intentional correctness work — the existing behavior in `identity/generator.py` is a known bug where `MISTRAL_API_KEY` would silently overwrite `OPENAI_API_KEY`
- `Analyzer(provider=..., api_key=..., model=...)` makes notebook usage clean: no config file required for quick experiments
- ConfigError at construction (not at analyze-time) mirrors the "no silent failures" principle established in Phase 1

</specifics>

<code_context>
## Existing Code Insights

### Reusable Assets
- `identity/generator.py`: `load_llm_config()`, `validate_llm_config()`, `_build_model_string()`, `_call_llm()` — these contain the provider abstraction logic Phase 3 needs to promote and extend. Phase 3 should refactor these to the shared config layer rather than duplicate.
- `src/business_generator/config.py`: `CONFIG_PATH` already points to `data/config.json` — Phase 3 adds provider config constants here or in a new `config_loader.py`
- `identity/pipeline.py`: `IdentityResult` / `IdentityStatus` dataclass pattern — `AnalysisResult`, `SourceRef`, `ChartSpec` should follow the same `@dataclass` + `Enum` approach

### Established Patterns
- **Result types as dataclasses**: `@dataclass` + status Enum — apply to `AnalysisResult`, `SourceRef`, `ChartSpec`
- **Fail-fast with clear messages**: `validate_llm_config()` returns an error string; Phase 3 promotes this to a `ConfigError` exception at construction time
- **Config via `pathlib.Path`**: `CONFIG_PATH` uses `Path(__file__)`-relative resolution — consistent for any new config paths
- **No business logic in managers**: `identity/manager.py` is a thin facade — `Analyzer` should follow the same pattern (thin public surface, delegates to internal modules)

### Integration Points
- `identity/generator.py` is the primary consumer of LLM config today — Phase 3's refactored config loader must remain backward-compatible with `generate_identity()` call sites
- `Analyzer.analyze()` will eventually call the report generation layer (Phase 6) — the contract locked here must accommodate that future call path
- `data/config.json` is shared state between identity generation and analysis — Phase 3 owns the schema definition for this file

</code_context>

<deferred>
## Deferred Ideas

None — discussion stayed within phase scope.

</deferred>

---

*Phase: 03-llm-configuration-sdk-api-contract*
*Context gathered: 2026-03-15*
