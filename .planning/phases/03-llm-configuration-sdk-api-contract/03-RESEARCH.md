# Phase 3: LLM Configuration + SDK API Contract - Research

**Researched:** 2026-03-15
**Domain:** LiteLLM provider abstraction, config schema, SDK contract design
**Confidence:** HIGH

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions

**SDK Analyzer contract**
- Primary entry point: `analyzer.analyze(question)` — single method, returns a structured `AnalysisResult`
- Construction: `Analyzer(provider=..., api_key=..., model=...)` — explicit keyword args, no file dependency at construction time
- Blend ratio and other runtime parameters injected at construction time, not per-call
- `AnalysisResult` contains: `narrative: str`, `sources: list[SourceRef]`, `charts_data: list[ChartSpec]`
- `Analyzer` is analysis-only — ingestion is exposed via separate import (`from business_generator.ingestion import ingest`), not bundled into Analyzer
- Config validation fires at `Analyzer.__init__` — raises `ConfigError` with a clear message + example JSON before any call is made
- `Analyzer` is analysis-focused; SDK-04 full-pipeline runability is achieved by combining Analyzer with the separate ingestion import

**Config schema completeness**
- Full schema: `provider`, `model`, `api_key`, `temperature`, `max_tokens`, `timeout_seconds`, `base_url`
- `base_url` required for Ollama (defaults to `http://localhost:11434`); optional for other providers (for custom endpoints)
- `temperature`, `max_tokens`, `timeout_seconds` have sensible defaults if omitted — not required fields
- No schema version field in v1 — over-engineering for a schema this simple

**Env var resolution**
- Provider-matched env var wins: `provider=openai` reads `OPENAI_API_KEY`, `provider=anthropic` reads `ANTHROPIC_API_KEY`, `provider=mistral` reads `MISTRAL_API_KEY`, `provider=ollama` defaults `api_key='ollama'`
- Replaces the existing "last write wins" multi-var mapping in `identity/generator.py`
- `LLM_PROVIDER` and `LLM_MODEL` env vars still override config file values (already established in Phase 2)

**Config management**
- Config setup: direct JSON file edit only — users create `data/config.json` manually from a documented example in README
- No programmatic write API (`save_config()`) in v1 — config is static setup, not runtime state
- Phase 7 dashboard can write `data/config.json` directly without a helper function

**Integration test strategy**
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

### Deferred Ideas (OUT OF SCOPE)
None — discussion stayed within phase scope.
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|-----------------|
| CONFIG-01 | User can configure OpenAI as the LLM provider (GPT-4o, GPT-4 Turbo, etc.) | LiteLLM model strings `gpt-4o`, `gpt-4-turbo` route to OpenAI with bare model names (no prefix); `OPENAI_API_KEY` env var |
| CONFIG-02 | User can configure Anthropic as the LLM provider (Claude models) | LiteLLM requires `anthropic/claude-3-5-sonnet-20241022` format; `ANTHROPIC_API_KEY` env var; existing `_build_model_string()` handles this correctly |
| CONFIG-03 | User can configure Mistral as the LLM provider | LiteLLM `mistral/mistral-large-latest` format; `MISTRAL_API_KEY` env var; `response_format` supported |
| CONFIG-04 | User can configure Ollama for fully local/offline LLM inference | LiteLLM `ollama/model-name` format; `base_url` param for localhost; skip integration test if unreachable |
| SDK-03 | SDK has a documented public API contract designed before implementation | `Analyzer` class interface — method signatures, `AnalysisResult`/`SourceRef`/`ChartSpec` types — specified in plan 03-03 |
</phase_requirements>

---

## Summary

Phase 3 has three distinct deliverables: (1) a shared `config_loader.py` module that fixes the known "last write wins" env var bug and adds full config validation with `ConfigError`, (2) integration tests covering one round-trip per provider proving the config-load → LiteLLM call → JSON parse chain, and (3) the documented `Analyzer` SDK contract locked before Phase 8 implements it.

LiteLLM 1.82.1 is already installed and in use. The existing `_build_model_string()` and `_call_llm()` logic in `identity/generator.py` is correct — the only bugs are the "last write wins" env var mapping and `validate_llm_config()` returning a string instead of raising `ConfigError`. The refactoring work is about promoting these functions to a shared location, not rewriting them.

The `Analyzer` contract design is architectural specification work — no runtime code executes. The output is a `src/business_generator/analyzer.py` stub with full docstrings and type annotations that Phase 8 will fill in.

**Primary recommendation:** Refactor `load_llm_config()` and `validate_llm_config()` into `src/business_generator/config_loader.py`, fix env var resolution, promote `validate_llm_config` to raise `ConfigError`, then write the `Analyzer` stub with `AnalysisResult`, `SourceRef`, `ChartSpec` dataclasses.

## Standard Stack

### Core

| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| litellm | 1.82.1 (installed) | Provider-agnostic LLM completion API | Already in use; single `completion()` call routes to any provider |
| pytest | current (dev dep) | Unit + integration tests | Project standard |

### Supporting

| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| os / pathlib | stdlib | Env var reading, path resolution | Already used in `config.py` |
| dataclasses | stdlib | `AnalysisResult`, `SourceRef`, `ChartSpec` result types | Follow project `IdentityResult` pattern |
| json | stdlib | Config file read/write, error messages | Already used in `generator.py` |

### Alternatives Considered

| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| `@dataclass` result types | `pydantic.BaseModel` | `CompanyIdentity` uses Pydantic for LLM validation; result types use dataclass — maintain distinction. Don't switch `AnalysisResult` to Pydantic |
| Manual config schema | pydantic `BaseSettings` | Over-engineered for a 6-field JSON config; adds a dependency; CONTEXT.md confirms plain JSON + manual validation |
| `@pytest.mark.skipif` per test | `pytest-vcr` cassettes | CONTEXT.md explicitly forbids VCR — real calls or skip |

**No new dependencies required for this phase.**

## Architecture Patterns

### Recommended Project Structure After Phase 3

```
src/business_generator/
├── config.py              # (existing) CONFIG_PATH, DB_PATH constants
├── config_loader.py       # NEW: load_llm_config(), validate_llm_config(), ConfigError
├── analyzer.py            # NEW: Analyzer stub, AnalysisResult, SourceRef, ChartSpec
├── identity/
│   ├── generator.py       # REFACTORED: imports from config_loader, removes local functions
│   └── ...
tests/
├── test_config_loader.py  # NEW: unit tests for env var resolution, validation, ConfigError
├── test_analyzer_contract.py  # NEW: contract tests (init, ConfigError, return types)
├── test_integration_providers.py  # NEW: @pytest.mark.integration real API round-trips
```

### Pattern 1: Provider-Matched Env Var Resolution

**What:** Map provider name to its specific env var — avoid the "last write wins" bug where `MISTRAL_API_KEY` silently overwrites an `OPENAI_API_KEY` already loaded.

**When to use:** Always — in `load_llm_config()` after the JSON file is read.

**Example:**
```python
# Source: existing identity/generator.py + fix from 03-CONTEXT.md
_PROVIDER_ENV_KEY_MAP = {
    "openai":    "OPENAI_API_KEY",
    "anthropic": "ANTHROPIC_API_KEY",
    "mistral":   "MISTRAL_API_KEY",
    # ollama: no env var — api_key defaults to 'ollama'
}

def load_llm_config(config_path: Path) -> dict:
    config: dict = {}
    if config_path.exists():
        config = json.loads(config_path.read_text())

    # Provider/model overrides first
    for env_key, cfg_key in [("LLM_PROVIDER", "provider"), ("LLM_MODEL", "model")]:
        if env_key in os.environ:
            config[cfg_key] = os.environ[env_key]

    # Then provider-matched api_key — no more last-write-wins
    provider = config.get("provider", "")
    env_key = _PROVIDER_ENV_KEY_MAP.get(provider)
    if env_key and env_key in os.environ:
        config["api_key"] = os.environ[env_key]

    return config
```

### Pattern 2: ConfigError at Construction

**What:** `validate_llm_config()` raises `ConfigError` (not returns a string) — fails at `Analyzer.__init__`, not at first `analyze()` call.

**When to use:** Both in `Analyzer.__init__` and as a guard in `generate_identity()` call path.

**Example:**
```python
# Source: 03-CONTEXT.md decisions + project "no silent failures" principle
class ConfigError(Exception):
    """Raised when LLM configuration is missing or invalid."""
    pass

def validate_llm_config(config: dict) -> None:
    """Validate required config keys. Raises ConfigError if invalid."""
    if config.get("provider") == "ollama" and not config.get("api_key"):
        config["api_key"] = "ollama"

    required = {"provider", "model", "api_key"}
    missing = required - set(config.keys())
    if missing:
        raise ConfigError(
            f"LLM config missing required keys: {', '.join(sorted(missing))}.\n"
            "Set in data/config.json or via environment variables.\n"
            'Example: {"provider": "openai", "model": "gpt-4o", "api_key": "sk-..."}'
        )
```

### Pattern 3: LiteLLM kwargs Construction

**What:** Build the `litellm.completion()` kwargs dict from resolved config, mapping config keys to LiteLLM param names.

**Critical mapping:** Config key `timeout_seconds` maps to LiteLLM param `timeout`. The `base_url` param in `litellm.completion()` is confirmed correct (verified against installed 1.82.1 signature — `api_base` is the docs alias but `base_url` is the actual Python parameter).

**Example:**
```python
# Source: verified against litellm.completion() signature in LiteLLM 1.82.1
def _build_litellm_kwargs(config: dict, messages: list) -> dict:
    kwargs = dict(
        model=_build_model_string(config["provider"], config["model"]),
        messages=messages,
        api_key=config["api_key"],
        response_format={"type": "json_object"},
    )
    # Optional config fields — only pass if present
    if "temperature" in config:
        kwargs["temperature"] = config["temperature"]
    if "max_tokens" in config:
        kwargs["max_tokens"] = config["max_tokens"]
    if "timeout_seconds" in config:
        kwargs["timeout"] = config["timeout_seconds"]  # note: config key != litellm param
    if config["provider"] == "ollama" or "base_url" in config:
        kwargs["base_url"] = config.get("base_url", "http://localhost:11434")
    return kwargs
```

### Pattern 4: Analyzer Stub (SDK Contract)

**What:** Full type-annotated stub with `NotImplementedError` bodies — serves as the approved contract before Phase 8 implements it.

**When to use:** Implement in plan 03-03; Phase 8 fills in the bodies without changing signatures.

**Example:**
```python
# Source: 03-CONTEXT.md locked decisions
from dataclasses import dataclass, field
from typing import Optional

@dataclass
class SourceRef:
    """A single attributed source for a claim in the analysis narrative."""
    doc_id: str
    excerpt: str
    source_label: str  # filename or URL

@dataclass
class ChartSpec:
    """Specification for a chart to be rendered in the report."""
    chart_type: str   # e.g. "line", "bar", "sentiment_timeline"
    title: str
    data: dict        # provider-agnostic data payload

@dataclass
class AnalysisResult:
    """Structured return type from Analyzer.analyze()."""
    narrative: str
    sources: list[SourceRef] = field(default_factory=list)
    charts_data: list[ChartSpec] = field(default_factory=list)

class Analyzer:
    """Public SDK entry point for running market analysis.

    Args:
        provider: LLM provider name ('openai', 'anthropic', 'mistral', 'ollama')
        api_key: API key for the provider. For Ollama, defaults to 'ollama'.
        model: Model name (e.g. 'gpt-4o', 'claude-3-5-sonnet-20241022')
        temperature: Sampling temperature (default: 0.3)
        max_tokens: Max tokens in response (default: 2000)
        timeout_seconds: Request timeout in seconds (default: 60)
        base_url: Custom endpoint base URL. Required for Ollama (default: http://localhost:11434)
        blend_ratio: 0.0–1.0 weight for market signals vs internal docs (default: 0.5)

    Raises:
        ConfigError: If required config keys are missing or invalid.
    """

    def __init__(
        self,
        provider: str,
        api_key: str,
        model: str,
        temperature: float = 0.3,
        max_tokens: int = 2000,
        timeout_seconds: int = 60,
        base_url: Optional[str] = None,
        blend_ratio: float = 0.5,
    ) -> None:
        ...  # validate_llm_config() raises ConfigError here

    def analyze(self, question: str) -> AnalysisResult:
        """Run analysis against the question using ingested documents and market signals.

        Args:
            question: Natural language strategic question (e.g. "What is our market position?")

        Returns:
            AnalysisResult with narrative, attributed sources, and chart data.

        Raises:
            RuntimeError: If no approved company identity exists.
        """
        raise NotImplementedError("Phase 8 implementation")
```

### Pattern 5: Integration Test with Real API Skip

**What:** Mark slow/real-network tests with `@pytest.mark.integration`, skip unless provider env var is set.

**Example:**
```python
# Source: 03-CONTEXT.md test strategy + pytest docs
import os
import pytest
from business_generator.identity.manager import generate_identity

@pytest.mark.integration
@pytest.mark.skipif(
    not os.getenv("OPENAI_API_KEY"),
    reason="OPENAI_API_KEY not set — skipping live OpenAI integration test",
)
def test_openai_identity_round_trip():
    """CONFIG-01: full config-load → LiteLLM → JSON parse → Pydantic round trip."""
    config = {
        "provider": "openai",
        "model": "gpt-4o-mini",   # cheaper model for integration tests
        "api_key": os.environ["OPENAI_API_KEY"],
    }
    result = generate_identity(config=config)
    assert result.status.value == "success"
    assert result.identity is not None
    assert result.identity.company_name  # non-empty
```

### Anti-Patterns to Avoid

- **Passing `timeout_seconds` directly to `litellm.completion()`:** The LiteLLM param is `timeout`, not `timeout_seconds`. The config uses `timeout_seconds` as the field name (human-readable), but the kwarg must be renamed when building the call.
- **Calling `validate_llm_config()` at analyze-time:** Validation must happen at `Analyzer.__init__` — "no silent failures" principle. Never delay this check.
- **Using bare `claude-3-5-sonnet-20241022` for Anthropic:** LiteLLM cannot infer the provider from bare Claude model names. The model string MUST be `anthropic/claude-3-5-sonnet-20241022`. The existing `_build_model_string()` handles this correctly — do not remove or bypass it.
- **Mutating the config dict in `validate_llm_config()`:** The current code sets `config["api_key"] = "ollama"` as a side effect. This is acceptable but must be documented — callers should not cache the pre-validation dict.
- **`from tests.conftest import ...` in test files:** The existing `test_identity_generator.py` has an import error because it uses `from tests.conftest import mock_llm_response`. Use relative conftest fixtures instead — pytest loads conftest.py automatically, no explicit import needed.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Multi-provider LLM routing | Custom HTTP clients per provider | `litellm.completion()` | Handles auth, retries, error normalization, model aliasing for 100+ providers |
| JSON output enforcement | Prompt-based "respond only with JSON" | `response_format={"type": "json_object"}` | LiteLLM 1.82.1 supports this for all 4 providers; Ollama KeyError bug was fixed (merged May 2025, pre-dating our installed version) |
| API key validation | Custom provider auth test | Real integration test with cheapest model | Skip pattern is correct — don't build a dry-run check |

**Key insight:** LiteLLM is already doing the hard work. Phase 3 is primarily plumbing work — fix the env var bug, promote shared functions, write the Analyzer stub.

## Common Pitfalls

### Pitfall 1: The "last write wins" env var bug
**What goes wrong:** If both `OPENAI_API_KEY` and `ANTHROPIC_API_KEY` are set in the environment (common on developer machines), `ANTHROPIC_API_KEY` silently overwrites the resolved `api_key` regardless of which provider the config file specifies.
**Why it happens:** The existing `env_map` in `generator.py` iterates all provider env vars unconditionally — `ANTHROPIC_API_KEY` is listed after `OPENAI_API_KEY` and always wins if set.
**How to avoid:** Provider-matched resolution — only check the env var that matches the configured provider.
**Warning signs:** Tests pass with OpenAI config but fail in CI where `ANTHROPIC_API_KEY` happens to be set.

### Pitfall 2: `timeout_seconds` key vs `timeout` LiteLLM param
**What goes wrong:** Passing `timeout_seconds=60` to `litellm.completion()` silently does nothing (unknown kwargs are absorbed by `**kwargs`). The actual timeout never applies.
**Why it happens:** The config schema uses `timeout_seconds` (human-readable), but `litellm.completion()` accepts `timeout` (verified against installed signature).
**How to avoid:** Always rename in `_build_litellm_kwargs()`: `kwargs["timeout"] = config["timeout_seconds"]`.
**Warning signs:** Requests hang indefinitely despite config having `"timeout_seconds": 30`.

### Pitfall 3: Anthropic model string without prefix
**What goes wrong:** `litellm.completion(model="claude-3-5-sonnet-20241022", ...)` raises `litellm.BadRequestError: LLM Provider NOT provided`.
**Why it happens:** LiteLLM cannot infer the Anthropic provider from bare Claude model names (unlike OpenAI where `gpt-4o` is unambiguous). The model must be `anthropic/claude-3-5-sonnet-20241022`.
**How to avoid:** `_build_model_string()` already handles this — never pass model directly from config without building the string.
**Warning signs:** `BadRequestError` with message "LLM Provider NOT provided" when using Anthropic.

### Pitfall 4: Unregistered pytest `integration` marker
**What goes wrong:** `pytest` emits `PytestUnknownMarkWarning: Unknown pytest.mark.integration` and tests may be skipped by strict mode.
**Why it happens:** Custom markers must be registered in `pyproject.toml` `[tool.pytest.ini_options]` markers list.
**How to avoid:** Add to `pyproject.toml`:
```toml
[tool.pytest.ini_options]
markers = [
    "integration: real API calls, skipped unless provider env vars are set",
]
```
**Warning signs:** Warning emitted during test collection; `pytest -m integration` may not work as expected.

### Pitfall 5: Ollama round-trip test blocking CI
**What goes wrong:** If the Ollama test doesn't skip cleanly when `localhost:11434` is unreachable, CI hangs or fails with a connection error that looks like a test failure.
**Why it happens:** `@pytest.mark.skipif` only checks at collection time — if the condition is "Ollama is reachable", a `requests.get()` at collection time adds latency and may itself hang.
**How to avoid:** Skip based on a simple env var flag (`OLLAMA_ENABLED=true`) rather than a live connectivity probe at collection time. Check connectivity only inside the test body, then call `pytest.skip()` imperatively.

```python
@pytest.mark.integration
def test_ollama_identity_round_trip():
    if not os.getenv("OLLAMA_ENABLED"):
        pytest.skip("OLLAMA_ENABLED not set — skipping Ollama integration test")
    # Attempt connection here, inside the test body
    ...
```

## Code Examples

### LiteLLM Provider Model Strings (verified in LiteLLM 1.82.1)

```python
# Source: verified via litellm.utils.get_llm_provider() against installed 1.82.1

# OpenAI — bare model name, no prefix
"gpt-4o"             # provider inferred as 'openai'
"gpt-4-turbo"        # provider inferred as 'openai'

# Anthropic — MUST have 'anthropic/' prefix
"anthropic/claude-3-5-sonnet-20241022"
"anthropic/claude-3-haiku-20240307"

# Mistral — MUST have 'mistral/' prefix
"mistral/mistral-large-latest"
"mistral/mistral-small-latest"

# Ollama — MUST have 'ollama/' prefix
"ollama/llama3.2"
"ollama/mistral"
```

### response_format Support (verified via litellm.get_supported_openai_params())

```python
# Source: verified against LiteLLM 1.82.1 — all 4 providers support response_format

# OpenAI:    response_format={"type": "json_object"}  -- supported
# Anthropic: response_format={"type": "json_object"}  -- supported
# Mistral:   response_format={"type": "json_object"}  -- supported
# Ollama:    response_format={"type": "json_object"}  -- supported
#            (KeyError bug was fixed in LiteLLM, merged May 7 2025)
```

### ConfigError Example in Analyzer.__init__

```python
# Source: 03-CONTEXT.md locked decisions
from business_generator.config_loader import ConfigError, load_llm_config, validate_llm_config
from business_generator.config import CONFIG_PATH

class Analyzer:
    def __init__(self, provider: str, api_key: str, model: str, **kwargs) -> None:
        # Build config from explicit args (no file dependency at init time)
        self._config = {
            "provider": provider,
            "api_key": api_key,
            "model": model,
            **{k: v for k, v in kwargs.items() if v is not None},
        }
        # Raises ConfigError immediately — not deferred to analyze()
        validate_llm_config(self._config)
```

### Detecting Ollama Connectivity in Test Body

```python
# Source: 03-CONTEXT.md integration test strategy
import httpx

def _ollama_is_running() -> bool:
    try:
        httpx.get("http://localhost:11434/api/tags", timeout=2.0)
        return True
    except Exception:
        return False

@pytest.mark.integration
def test_ollama_identity_round_trip(populated_chroma):
    if not os.getenv("OLLAMA_ENABLED"):
        pytest.skip("OLLAMA_ENABLED not set")
    if not _ollama_is_running():
        pytest.skip("Ollama not running at localhost:11434")
    # ... test body
```

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| Per-provider SDK clients (openai, anthropic) | `litellm.completion()` unified interface | LiteLLM existed at project start | Single call, identical interface for all providers |
| `response_format` broken for Ollama | `response_format` works for Ollama | LiteLLM PR #10611 merged May 7 2025 | No special JSON-handling code needed for Ollama |
| Returning error strings from validation | Raising `ConfigError` exception | Phase 3 refactor | Fail-fast at construction, consistent with project "no silent failures" principle |

**Deprecated/outdated in this codebase:**
- The "last write wins" env var mapping in `identity/generator.py` — replaced by provider-matched resolution in `config_loader.py`
- `validate_llm_config()` returning `str | None` — replaced by raising `ConfigError`
- `load_llm_config()` and `validate_llm_config()` living in `identity/generator.py` — promoted to shared `config_loader.py`

## Open Questions

1. **Default values for optional config fields**
   - What we know: `temperature`, `max_tokens`, `timeout_seconds` are optional; Claude's discretion per CONTEXT.md
   - What's unclear: exact sensible defaults for each provider
   - Recommendation: `temperature=0.3`, `max_tokens=2000`, `timeout_seconds=60` — conservative defaults that work across all 4 providers; Ollama may need a longer timeout given local hardware variability (suggest `120` for Ollama)

2. **Where to put `ConfigError` in the module hierarchy**
   - What we know: it must be importable by `Analyzer` and by `generator.py`
   - What's unclear: top-level `business_generator.exceptions` vs inline in `config_loader.py`
   - Recommendation: define in `config_loader.py`, re-export from `business_generator/__init__.py` — simple, no extra module needed

3. **`_build_model_string()` — promote or duplicate?**
   - What we know: lives in `identity/generator.py`, needed by `config_loader.py` too
   - What's unclear: promote to `config_loader.py` or import from generator
   - Recommendation: move to `config_loader.py` since it's purely config-layer logic (maps provider + model → LiteLLM string), not identity logic; generator imports it from there

## Validation Architecture

### Test Framework

| Property | Value |
|----------|-------|
| Framework | pytest (current, dev dep) |
| Config file | `pyproject.toml` `[tool.pytest.ini_options]` |
| Quick run command | `pytest tests/test_config_loader.py tests/test_analyzer_contract.py -x -q` |
| Full suite command | `pytest tests/ -q --ignore=tests/test_integration_providers.py` |

### Phase Requirements → Test Map

| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| CONFIG-01 | OpenAI config loads and calls LiteLLM correctly | integration | `pytest tests/test_integration_providers.py::test_openai_identity_round_trip -x` | ❌ Wave 0 |
| CONFIG-02 | Anthropic config loads and calls LiteLLM correctly | integration | `pytest tests/test_integration_providers.py::test_anthropic_identity_round_trip -x` | ❌ Wave 0 |
| CONFIG-03 | Mistral config loads and calls LiteLLM correctly | integration | `pytest tests/test_integration_providers.py::test_mistral_identity_round_trip -x` | ❌ Wave 0 |
| CONFIG-04 | Ollama config loads; test skips cleanly if unreachable | integration | `pytest tests/test_integration_providers.py::test_ollama_identity_round_trip -x` | ❌ Wave 0 |
| SDK-03 | Analyzer stub is importable, raises ConfigError on invalid init, analyze() raises NotImplementedError | unit | `pytest tests/test_analyzer_contract.py -x -q` | ❌ Wave 0 |
| CONFIG-01..04 (unit) | Provider-matched env var resolution; no last-write-wins | unit | `pytest tests/test_config_loader.py -x -q` | ❌ Wave 0 |

### Sampling Rate
- **Per task commit:** `pytest tests/test_config_loader.py tests/test_analyzer_contract.py -x -q`
- **Per wave merge:** `pytest tests/ -q --ignore=tests/test_integration_providers.py`
- **Phase gate:** Full suite green (excluding integration) before `/gsd:verify-work`

### Wave 0 Gaps
- [ ] `tests/test_config_loader.py` — unit tests for `load_llm_config()`, `validate_llm_config()`, `ConfigError`, provider-matched env var resolution — covers CONFIG-01..04 unit path
- [ ] `tests/test_analyzer_contract.py` — unit tests for `Analyzer.__init__` raises `ConfigError`, `analyze()` raises `NotImplementedError`, `AnalysisResult`/`SourceRef`/`ChartSpec` are importable — covers SDK-03
- [ ] `tests/test_integration_providers.py` — `@pytest.mark.integration` real API tests — covers CONFIG-01..04 integration path
- [ ] `pyproject.toml` `markers` entry — register `integration` marker to suppress `PytestUnknownMarkWarning`
- [ ] Fix `tests/test_identity_generator.py` import: change `from tests.conftest import mock_llm_response` to inline helper or conftest fixture — pre-existing bug that blocks test collection

## Sources

### Primary (HIGH confidence)
- LiteLLM 1.82.1 installed package — `litellm.completion()` signature verified directly via `inspect.signature()`; `base_url`, `api_key`, `timeout`, `max_tokens`, `temperature` all confirmed parameter names
- `litellm.utils.get_llm_provider()` verified model string routing for all 4 providers in the installed package
- `litellm.get_supported_openai_params()` verified `response_format` is listed for all 4 providers
- `litellm.supports_response_schema()` confirmed: OpenAI=True, Mistral=True, Anthropic=False, Ollama=False (but json_object mode is distinct from response_schema)
- Existing codebase: `identity/generator.py`, `identity/pipeline.py`, `identity/models.py`, `identity/manager.py`, `config.py` all read directly

### Secondary (MEDIUM confidence)
- [LiteLLM Ollama docs](https://docs.litellm.ai/docs/providers/ollama) — confirms `ollama/model-name` format and `api_base` in doc examples (note: actual Python param verified as `base_url` against installed package)
- [LiteLLM Mistral docs](https://docs.litellm.ai/docs/providers/mistral) — confirms `mistral/model-name` format and `MISTRAL_API_KEY` env var
- [LiteLLM Anthropic docs](https://docs.litellm.ai/docs/providers/anthropic) — confirms `anthropic/model-name` format and current Claude model identifiers
- [LiteLLM PR #10611](https://github.com/BerriAI/litellm/pull/10611) — Ollama JSON response format KeyError fix, merged May 7 2025 (pre-dates installed 1.82.1)

### Tertiary (LOW confidence)
- [LiteLLM Issue #12012](https://github.com/BerriAI/litellm/issues/12012) — Mistral response_format bug report; `supports_response_schema()` returning False for Mistral is acknowledged but `response_format` param itself passes correctly

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH — LiteLLM 1.82.1 installed, all params verified programmatically
- Architecture: HIGH — directly derived from existing codebase patterns and CONTEXT.md locked decisions
- Pitfalls: HIGH for items 1-4 (verified), MEDIUM for item 5 (Ollama CI hang — observed pattern, not reproduced)

**Research date:** 2026-03-15
**Valid until:** 2026-04-15 (LiteLLM moves fast; re-verify if upgrading beyond 1.82.1)
