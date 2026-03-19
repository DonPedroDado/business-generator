# Phase 2: Company Identity Pin - Research

**Researched:** 2026-03-15
**Domain:** LiteLLM structured generation, SQLite persistence, Pydantic v2 schemas, prompt injection
**Confidence:** HIGH

---

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions

**Summary structure**
- Structured fields, not free-form prose: `company_name`, `industry`, `core_products` (list), `differentiators` (list), `strategic_priorities` (list), plus an optional `additional_context` free-text field
- All five fields are included in the Pydantic `CompanyIdentity` model
- When injected into LLM prompts, the structured fields are rendered as a natural-language prose paragraph (not YAML/JSON)

**Regeneration policy**
- Generation is only triggered by explicit user request — never automatic, never triggered by ingesting new documents
- If no documents are ingested yet, fail with a clear error: "No documents ingested yet"
- When the user regenerates over an existing approved identity, show a diff between old and new — user must explicitly approve the new version before the pin is updated
- SQLite keeps the last 3 approved versions so the user can revert if a regeneration produces a worse result

**Edit & approve UX**
- Field-by-field editing: each Pydantic field is independently editable
- Explicit "Approve & Pin" action required — editing alone does not update the active pin; no analysis runs with a draft/unapproved identity
- Source chunk traceability: the identity panel shows which ingested document chunks were used to generate each field

**LLM bootstrapping**
- Phase 2 reads LLM config from `data/config.json` using the env-var + config-file pattern
- Minimum config: `provider` (openai/anthropic/mistral/ollama), `model`, `api_key`
- Temperature and other params use locked defaults
- If the LLM call fails (bad API key, no network): clear error message, nothing saved, no partial identity persisted
- No throwaway code — Phase 3 extends this config schema, it does not replace it

### Claude's Discretion
- Exact SQLite schema column names and migration strategy
- Pydantic field validation rules (e.g., max list length for products/differentiators)
- Prose template used to render structured fields into prompt paragraph
- Version history pruning strategy (keep last 3 by timestamp)

### Deferred Ideas (OUT OF SCOPE)
None — discussion stayed within phase scope.
</user_constraints>

---

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|-----------------|
| IDENTITY-01 | Tool auto-generates a company identity summary from uploaded internal documents after ingestion | LiteLLM `completion()` with `response_format={"type":"json_object"}` + `max_tokens=500`; ChromaDB `get()` with `limit` to sample chunks; `CompanyIdentity` Pydantic model parsed from JSON response |
| IDENTITY-02 | User can review and edit the auto-generated company identity summary before it is pinned | Field-by-field editing of `CompanyIdentity` fields; `difflib.unified_diff` for showing changes; explicit "Approve & Pin" writes to SQLite; `status` column enforces `draft` vs `approved` state |
| IDENTITY-03 | Company identity summary is injected as an immutable prefix in every LLM prompt, regardless of blend ratio | `render_prose()` converts structured fields to a natural-language paragraph; injected at primacy position (first system message or prepended to system); `identity_store.get_active()` called on every LLM request; debug logging verifies injection |
</phase_requirements>

---

## Summary

Phase 2 builds the identity pin on three pillars: a LiteLLM-based generator that queries ChromaDB chunks and returns structured JSON; a SQLite store that persists up to 3 approved versions with `draft`/`approved` status; and a prose injector that prepends the rendered identity to every LLM prompt at the primacy position.

All required dependencies are already installed in the project venv: LiteLLM 1.82.2 (`litellm.completion` with `response_format` and `api_key` params confirmed), Pydantic 2.12.5 (v2 validators, `model_dump_json`, `model_validate` all confirmed), SQLite 3.50.4 (stdlib, WAL mode confirmed), `difflib` (stdlib, `unified_diff` confirmed), and `tiktoken` (already used by chunker). No new `pyproject.toml` dependencies are required for the core identity feature.

The established project patterns — `@dataclass` result types with status enums, singleton resource clients, `pathlib.Path` resolution from `__file__`, `unittest.mock.patch` for LLM calls in tests — all transfer directly to this phase. The identity module mirrors the ingestion module's structure: `identity/store.py` (SQLite CRUD), `identity/generator.py` (LiteLLM call), `identity/injector.py` (prompt prefix), `identity/pipeline.py` (`IdentityResult` dataclass), coordinated by `identity/manager.py`.

**Primary recommendation:** Implement `CompanyIdentity` as a Pydantic v2 `BaseModel`, store the approved version as JSON in SQLite, generate via `litellm.completion(..., response_format={"type":"json_object"}, max_tokens=500)`, and inject via a `render_prose()` function that produces a single natural-language paragraph prepended to every system prompt.

---

## Standard Stack

### Core (all already installed — no new deps needed)

| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| `litellm` | 1.82.2 | Multi-provider LLM calls (OpenAI/Anthropic/Mistral/Ollama) | Already in venv; `completion()` accepts `api_key`, `response_format`, `max_tokens`, `base_url` directly — no env var required |
| `pydantic` | 2.12.5 | `CompanyIdentity` schema, validation, JSON serialization | Already in venv; v2 `BaseModel`, `field_validator`, `model_dump_json()`, `model_validate()` all confirmed working |
| `sqlite3` | 3.50.4 (stdlib) | Identity version store — 3-version history, status tracking | No extra dep; WAL mode confirmed; `row_factory = sqlite3.Row` enables dict-style access |
| `difflib` | stdlib | `unified_diff` for showing old-vs-new identity before approval | Already used by Python; produces clean unified diff output confirmed |
| `tiktoken` | (existing) | Token counting for 500-token budget enforcement in generation | Already in venv (used by chunker); `cl100k_base` encoder initialized at module level |
| `json` | stdlib | `response_format={"type":"json_object"}` parsing; SQLite field serialization | No extra dep needed |

### Supporting (stdlib/already present)

| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| `pathlib.Path` | stdlib | `IDENTITY_DB_PATH` and `CONFIG_PATH` resolution | Same pattern as `DB_PATH` in `config.py` |
| `datetime` | stdlib | ISO timestamp for `pinned_at` field | Use `datetime.datetime.now(datetime.UTC).isoformat()` (not deprecated `utcnow()`) |
| `unittest.mock` | stdlib | Mock `litellm.completion` in tests | Established pattern in `test_web.py`; use `patch('litellm.completion', return_value=mock)` |

### Alternatives Considered

| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| `{"type":"json_object"}` JSON mode | Pydantic `response_format=CompanyIdentity` (structured output) | Structured output requires OpenAI function-calling support — not universal across all 4 providers; JSON mode + manual parse is more portable |
| SQLite `sqlite3` stdlib | SQLAlchemy, `aiosqlite` | Overkill for a single-table store with 3 rows max; stdlib keeps zero new deps |
| `difflib.unified_diff` | `deepdiff`, `jsondiff` | stdlib is sufficient; no new dep needed |

**Installation:** No new packages required. All dependencies already installed.

---

## Architecture Patterns

### Recommended Project Structure

```
src/business_generator/
├── config.py                 # ADD: IDENTITY_DB_PATH, CONFIG_PATH constants
├── ingestion/                # Phase 1 (unchanged)
└── identity/
    ├── __init__.py
    ├── models.py             # CompanyIdentity Pydantic model + IdentityVersion dataclass
    ├── generator.py          # LiteLLM call, chunk sampling, JSON parse → CompanyIdentity
    ├── store.py              # SQLite singleton, CRUD, version pruning (keep last 3)
    ├── injector.py           # render_prose() + inject_identity() for prompt prefix
    ├── pipeline.py           # IdentityResult dataclass + IdentityStatus enum
    └── manager.py            # Public API: generate(), approve(), revert(), get_active()

tests/
├── conftest.py               # ADD: tmp_identity_db fixture, mock_llm_response fixture
├── test_identity_generator.py
├── test_identity_store.py
└── test_identity_injector.py
```

### Pattern 1: CompanyIdentity Pydantic Model (IDENTITY-01, IDENTITY-02)

**What:** Structured schema with field-level validation; serializes to/from JSON for SQLite storage.
**When to use:** All identity data flows through this model — generation output, user edits, SQLite reads.

```python
# Source: verified via .venv/bin/python interactive testing
from pydantic import BaseModel, Field, field_validator
from typing import Optional

class CompanyIdentity(BaseModel):
    company_name: str = Field(..., max_length=200)
    industry: str = Field(..., max_length=200)
    core_products: list[str] = Field(..., min_length=1, max_length=10)
    differentiators: list[str] = Field(..., min_length=1, max_length=10)
    strategic_priorities: list[str] = Field(..., min_length=1, max_length=10)
    additional_context: Optional[str] = Field(default=None, max_length=1000)

    @field_validator('core_products', 'differentiators', 'strategic_priorities', mode='before')
    @classmethod
    def non_empty_list(cls, v: list) -> list:
        if not isinstance(v, list) or len(v) == 0:
            raise ValueError('must be a non-empty list')
        return v
```

### Pattern 2: IdentityResult Dataclass (mirrors IngestResult)

**What:** Return type for all identity operations — same pattern as `IngestResult` in `pipeline.py`.
**When to use:** `generate()`, `approve()`, `revert()` all return this type.

```python
# Source: mirrors src/business_generator/ingestion/pipeline.py pattern
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional
from business_generator.identity.models import CompanyIdentity

class IdentityStatus(Enum):
    SUCCESS = "success"
    NO_DOCUMENTS = "no_documents"   # no docs ingested yet
    LLM_ERROR = "llm_error"        # API failure
    VALIDATION_ERROR = "validation_error"  # LLM returned invalid JSON
    NOT_FOUND = "not_found"        # no approved identity exists

@dataclass
class IdentityResult:
    status: IdentityStatus
    identity: Optional[CompanyIdentity] = None
    version_num: Optional[int] = None
    diff: Optional[str] = None           # unified diff string (regeneration only)
    source_chunks: list[str] = field(default_factory=list)  # chunk IDs per field
    error: Optional[str] = None
```

### Pattern 3: LiteLLM Generation with JSON Mode (IDENTITY-01)

**What:** Query ChromaDB for top N chunks, call LiteLLM with JSON mode + 500-token budget, parse response into `CompanyIdentity`.
**When to use:** `generate()` function in `identity/generator.py`.

```python
# Source: verified via .venv interactive testing — response_format, max_tokens, api_key confirmed
import json
import litellm
from business_generator.identity.models import CompanyIdentity

IDENTITY_SYSTEM_PROMPT = """You are analyzing internal business documents to extract a company identity.
Return a JSON object with exactly these fields:
- company_name: string
- industry: string
- core_products: list of strings (1-10 items)
- differentiators: list of strings (1-10 items)
- strategic_priorities: list of strings (1-10 items)
- additional_context: string or null

Be concise. Total response must fit in 500 tokens."""

def _build_model_string(provider: str, model: str) -> str:
    """LiteLLM uses 'provider/model' format for non-OpenAI providers."""
    if provider == "openai":
        return model          # e.g. "gpt-4o"
    return f"{provider}/{model}"  # e.g. "anthropic/claude-3-5-sonnet-20241022"

def _call_llm(chunks: list[str], config: dict) -> CompanyIdentity:
    model_str = _build_model_string(config["provider"], config["model"])
    user_content = "\n\n---\n\n".join(chunks[:50])  # cap at 50 chunks

    kwargs = dict(
        model=model_str,
        messages=[
            {"role": "system", "content": IDENTITY_SYSTEM_PROMPT},
            {"role": "user", "content": f"Documents:\n\n{user_content}"},
        ],
        response_format={"type": "json_object"},
        max_tokens=500,
        temperature=0.1,
        api_key=config["api_key"],
    )
    # Ollama needs base_url; OpenAI/Anthropic/Mistral do not
    if config["provider"] == "ollama":
        kwargs["base_url"] = config.get("base_url", "http://localhost:11434")

    response = litellm.completion(**kwargs)
    raw = response.choices[0].message.content
    return CompanyIdentity.model_validate(json.loads(raw))
```

### Pattern 4: SQLite Store with Singleton Connection (IDENTITY-02)

**What:** Single-table SQLite store; `identity_versions` holds approved versions; prunes to 3 on insert; `status` column tracks `draft` vs `approved`.
**When to use:** `identity/store.py` — mirrors `ingestion/store.py` singleton pattern.

```python
# Source: verified via .venv/bin/python SQLite testing
import sqlite3
from pathlib import Path

_conn: sqlite3.Connection | None = None

def get_connection(db_path: Path) -> sqlite3.Connection:
    global _conn
    if _conn is None:
        db_path.parent.mkdir(parents=True, exist_ok=True)
        _conn = sqlite3.connect(str(db_path), check_same_thread=False)
        _conn.row_factory = sqlite3.Row
        _conn.execute("PRAGMA journal_mode=WAL")
        _migrate(_conn)
    return _conn

def _migrate(conn: sqlite3.Connection) -> None:
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS identity_versions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            version_num INTEGER NOT NULL,
            status TEXT NOT NULL DEFAULT 'draft',
            pinned_at TEXT,
            data_json TEXT NOT NULL,
            source_chunks_json TEXT NOT NULL DEFAULT '[]'
        );
    """)
    conn.commit()
```

**Version pruning (keep last 3 approved):**

```python
# Source: verified via .venv/bin/python SQLite testing — correctly prunes to 3
def _prune_old_versions(conn: sqlite3.Connection) -> None:
    conn.execute("""
        DELETE FROM identity_versions
        WHERE status = 'approved'
          AND id NOT IN (
              SELECT id FROM identity_versions
              WHERE status = 'approved'
              ORDER BY version_num DESC
              LIMIT 3
          )
    """)
    conn.commit()
```

### Pattern 5: Prose Rendering for Prompt Injection (IDENTITY-03)

**What:** Convert structured `CompanyIdentity` fields to a natural-language paragraph; inject at primacy position (first in messages list as a system message).
**When to use:** `identity/injector.py`; called by every LLM prompt builder in Phases 3+.

```python
# Source: verified via .venv/bin/python testing — 72 tokens for typical identity (well within budget)
def render_prose(identity: CompanyIdentity) -> str:
    products = ", ".join(identity.core_products)
    diffs = ", ".join(identity.differentiators)
    priorities = ", ".join(identity.strategic_priorities)
    prose = (
        f"[COMPANY IDENTITY — DO NOT MODIFY]\n"
        f"{identity.company_name} operates in the {identity.industry} sector. "
        f"Core products include {products}. "
        f"Key differentiators: {diffs}. "
        f"Strategic priorities: {priorities}."
    )
    if identity.additional_context:
        prose += f" Additional context: {identity.additional_context}"
    return prose

def inject_identity(messages: list[dict], identity: CompanyIdentity) -> list[dict]:
    """Prepend identity as first system message (primacy position)."""
    identity_msg = {"role": "system", "content": render_prose(identity)}
    return [identity_msg] + messages
```

**Debug logging for injection verification (IDENTITY-03 success criterion):**

```python
import logging
log = logging.getLogger(__name__)

def inject_identity(messages: list[dict], identity: CompanyIdentity) -> list[dict]:
    identity_msg = {"role": "system", "content": render_prose(identity)}
    log.debug("IDENTITY INJECTED: company=%r industry=%r", identity.company_name, identity.industry)
    return [identity_msg] + messages
```

### Pattern 6: diff Display Before Approval (IDENTITY-02)

**What:** Show unified diff between current approved identity and newly generated one before user approves.
**When to use:** In `manager.regenerate()` when an existing approved identity exists.

```python
# Source: verified via .venv/bin/python testing — stdlib difflib produces clean unified diff
import difflib, json

def compute_diff(old: CompanyIdentity, new: CompanyIdentity) -> str:
    old_lines = json.dumps(old.model_dump(), indent=2).splitlines(keepends=True)
    new_lines = json.dumps(new.model_dump(), indent=2).splitlines(keepends=True)
    return "".join(difflib.unified_diff(
        old_lines, new_lines,
        fromfile="current (approved)",
        tofile="proposed (new)",
    ))
```

### Pattern 7: LLM Config Loading (env-var + config-file)

**What:** Load `data/config.json`; env vars (`LLM_PROVIDER`, `LLM_MODEL`, `OPENAI_API_KEY`, etc.) override file values.
**When to use:** `identity/generator.py`; Phase 3 extends this schema without replacing it.

```python
# Source: verified via .venv/bin/python testing
import json, os
from pathlib import Path

_REQUIRED_KEYS = {"provider", "model", "api_key"}

def load_llm_config(config_path: Path) -> dict:
    config = {}
    if config_path.exists():
        config = json.loads(config_path.read_text())
    # env var overrides
    for env_key, cfg_key in [("LLM_PROVIDER", "provider"), ("LLM_MODEL", "model"),
                               ("OPENAI_API_KEY", "api_key"), ("ANTHROPIC_API_KEY", "api_key"),
                               ("MISTRAL_API_KEY", "api_key")]:
        if env_key in os.environ:
            config[cfg_key] = os.environ[env_key]
    return config

def validate_llm_config(config: dict) -> str | None:
    """Returns error message string if config is invalid, None if valid."""
    missing = _REQUIRED_KEYS - set(config.keys())
    if missing:
        return f"LLM config missing required keys: {', '.join(sorted(missing))}. Set in data/config.json."
    return None
```

### Anti-Patterns to Avoid

- **Auto-generating on ingest:** IDENTITY-01 states generation is on explicit user request — never hook into `ingest()` automatically.
- **Partial identity persistence on LLM failure:** If `litellm.completion()` raises any exception, catch it, return `IdentityResult(status=IdentityStatus.LLM_ERROR, error=str(e))`, and write nothing to SQLite.
- **YAML/JSON in system prompt:** The locked decision requires prose paragraph rendering. YAML/JSON in system prompts causes LLM to treat it as data to analyze rather than context to incorporate.
- **Mutable identity prefix:** The prefix must be the same on every call. Never allow downstream code to modify the identity before injection — `inject_identity()` takes a fresh read from `store.get_active()` each time.
- **Calling `utcnow()`:** Python 3.12 deprecates `datetime.utcnow()`. Use `datetime.datetime.now(datetime.UTC).isoformat()` instead.
- **Singleton across test isolation:** The `_conn` global must be reset between tests. Provide a `tmp_identity_db` fixture that patches `get_connection()` to return an in-memory SQLite.

---

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Multi-provider LLM routing | Custom HTTP clients for each provider | `litellm.completion()` | LiteLLM handles OpenAI/Anthropic/Mistral/Ollama format differences, retries, and error normalization. Already installed. |
| JSON schema validation | Manual dict key checks | `CompanyIdentity.model_validate(json.loads(raw))` | Pydantic raises `ValidationError` with field-level messages on bad LLM output; handles None vs missing keys correctly |
| Diff computation | Line-by-line string comparison | `difflib.unified_diff` | stdlib; handles edge cases (empty fields, list reordering) correctly |
| Token counting | Character-based approximation | `tiktoken.get_encoding('cl100k_base').encode()` | Already initialized at module level in chunker; accurate token count for 500-token budget enforcement |
| SQLite migrations | Manual `IF NOT EXISTS` per column | `_migrate()` with `CREATE TABLE IF NOT EXISTS` | Single migration function called at connection time; clean pattern for adding columns in Phase 3 |

**Key insight:** The most dangerous DIY trap is hand-rolling provider-specific LLM clients — LiteLLM already normalizes the four required providers (OpenAI, Anthropic, Mistral, Ollama) with a single `completion()` call signature.

---

## Common Pitfalls

### Pitfall 1: LLM Returns Invalid JSON (IDENTITY-01)
**What goes wrong:** `response_format={"type":"json_object"}` reduces but does not eliminate malformed JSON from the LLM. `json.loads()` raises `JSONDecodeError`; `CompanyIdentity.model_validate()` raises `ValidationError` if fields are missing or wrong type.
**Why it happens:** Models occasionally emit partial JSON, truncate at `max_tokens`, or include explanatory text before the JSON object.
**How to avoid:** Wrap the entire `_call_llm()` body in `try/except (json.JSONDecodeError, ValidationError) as e`. Return `IdentityResult(status=IdentityStatus.VALIDATION_ERROR, error=str(e))`. Never partially save. Test with a fixture that returns malformed JSON.
**Warning signs:** `error` field on `IdentityResult` is non-None on first attempt.

### Pitfall 2: SQLite Singleton Leaking Between Tests
**What goes wrong:** The `_conn` global persists across tests because Python does not reset module-level state between test functions. Tests bleed identity data from prior test.
**Why it happens:** Same singleton pattern used in `ingestion/store.py` — works in production (one process), fails in test isolation without cleanup.
**How to avoid:** Provide a `tmp_identity_db` pytest fixture that patches `business_generator.identity.store._conn` to `None` before each test and uses a `tmp_path`-based SQLite file (not `:memory:` — `:memory:` with `check_same_thread=False` can interfere across threads in pytest-asyncio).
**Warning signs:** Tests pass individually but fail when run together.

### Pitfall 3: Ollama `api_key` Required by LiteLLM
**What goes wrong:** `litellm.completion()` validates that `api_key` is not None for some providers. Ollama is local and has no key, but the config schema requires `api_key`.
**Why it happens:** LiteLLM's internal validation may still require the field even for Ollama.
**How to avoid:** For `provider == "ollama"`, set `api_key = "ollama"` (a dummy non-empty string) in `validate_llm_config()`. Pass `base_url = config.get("base_url", "http://localhost:11434")` to `completion()`.
**Warning signs:** `AuthenticationError` or `api_key required` error on Ollama calls.

### Pitfall 4: 500-Token Budget Applied to LLM Output, Not Input
**What goes wrong:** `max_tokens=500` limits the LLM's response, not the input (chunks). If 50 chunks are passed as input and they total 25K tokens, the call will either fail (context window exceeded) or be very slow.
**Why it happens:** Token budget confusion — the 500-token limit is for the identity summary output; the input chunk set needs a separate limit.
**How to avoid:** Cap input to `get(include=['documents'], limit=50)` (50 chunks max). Optionally compute tiktoken count of the assembled prompt and truncate further if needed. The 500 `max_tokens` is correct for output enforcement.
**Warning signs:** `ContextWindowExceededError` or very slow generation times.

### Pitfall 5: Identity Not Found Raises Instead of Returning Status
**What goes wrong:** `store.get_active()` called before any identity is approved. If it raises `NotFoundError` instead of returning `None` or a typed result, every caller needs its own try/except.
**Why it happens:** SQLite `fetchone()` returns `None` when no rows match — easy to forget this case and call `dict(row)` on None, raising `TypeError`.
**How to avoid:** `get_active()` returns `Optional[CompanyIdentity]`. Callers check `if identity is None: return IdentityResult(status=IdentityStatus.NOT_FOUND)`. The injector raises a `RuntimeError("No approved identity — run generate() and approve() first")` when called without an approved identity.
**Warning signs:** `TypeError: 'NoneType' object is not subscriptable` in SQLite path.

### Pitfall 6: Config File Contains `api_key` Committed to Git
**What goes wrong:** `data/config.json` with a real API key gets committed.
**Why it happens:** `data/` directory is already in `.gitignore` (holds `chroma_db/`), so this should be safe — but must be verified.
**How to avoid:** Confirm `data/` is in `.gitignore`. Document in `data/config.json.example` that the file is gitignored. Use env var override pattern so CI never needs the file.
**Warning signs:** `data/config.json` appears in `git status`.

---

## Code Examples

### Full Mock Pattern for LiteLLM in Tests

```python
# Source: verified via .venv/bin/python testing — matches test_web.py mock pattern
import json
from unittest.mock import MagicMock, patch
from business_generator.identity.generator import generate_identity

def _make_mock_llm_response(identity_dict: dict) -> MagicMock:
    mock = MagicMock()
    mock.choices[0].message.content = json.dumps(identity_dict)
    return mock

VALID_IDENTITY_DICT = {
    "company_name": "Acme Corp",
    "industry": "Enterprise SaaS",
    "core_products": ["Project Suite"],
    "differentiators": ["AI-first"],
    "strategic_priorities": ["SMB growth"],
    "additional_context": None,
}

def test_generate_returns_success(tmp_identity_db, populated_chroma):
    with patch("litellm.completion", return_value=_make_mock_llm_response(VALID_IDENTITY_DICT)):
        result = generate_identity(config={"provider": "openai", "model": "gpt-4o", "api_key": "sk-test"})
    assert result.status == IdentityStatus.SUCCESS
    assert result.identity.company_name == "Acme Corp"
```

### Config Constants to Add to `config.py`

```python
# Source: follows existing DB_PATH pattern in config.py
from pathlib import Path
_PKG_ROOT = Path(__file__).resolve().parent.parent.parent

# Identity SQLite store
IDENTITY_DB_PATH = _PKG_ROOT / "data" / "identity.db"

# LLM config file (env-var + file pattern; shared with Phase 3)
CONFIG_PATH = _PKG_ROOT / "data" / "config.json"
```

### Injection Enforcement — Block Analysis Without Approved Identity

```python
# identity/manager.py — public API guard
def get_active_identity() -> IdentityResult:
    identity = store.get_active()
    if identity is None:
        return IdentityResult(
            status=IdentityStatus.NOT_FOUND,
            error="No approved company identity. Run generate_identity() then approve_identity() first.",
        )
    return IdentityResult(status=IdentityStatus.SUCCESS, identity=identity)
```

---

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| Provider-specific SDKs (openai, anthropic) | `litellm.completion()` unified interface | LiteLLM mainstream ~2023 | Single call works for all 4 providers; `api_key` + `base_url` passed per-call |
| `datetime.utcnow()` | `datetime.now(datetime.UTC)` | Python 3.12 | `utcnow()` deprecated in 3.12, removed in future |
| Pydantic v1 `@validator` | Pydantic v2 `@field_validator` | Pydantic 2.0 (2023) | v1 validators raise `UserWarning` in v2; project uses 2.12.5, use v2 syntax |
| JSON `response_format={"type":"json_object"}` | OpenAI-style structured output (`response_format=BaseModel`) | GPT-4o function calling | Structured output is more reliable but not universal across providers; JSON mode + Pydantic parse is safer for multi-provider support |

**Deprecated/outdated:**
- Pydantic v1 `@validator`: raises warning in v2; use `@field_validator` with `mode='before'`
- `datetime.utcnow()`: deprecated in Python 3.12; use `datetime.now(datetime.UTC)`

---

## Open Questions

1. **Chunk sampling strategy for identity generation**
   - What we know: `collection.get(include=['documents'], limit=50)` retrieves up to 50 chunks ordered by insertion order
   - What's unclear: whether insertion-order sampling is representative enough, or whether a spread sample (first N from each document) would produce better identity summaries
   - Recommendation: Use `limit=50` with insertion order for Wave 1 (simple, deterministic, testable). Add doc-spread sampling as a Wave 2 improvement if identity quality is poor.

2. **LiteLLM `response_format={"type":"json_object"}` compatibility with Ollama**
   - What we know: OpenAI and Anthropic support JSON mode; LiteLLM normalizes this
   - What's unclear: Ollama's JSON mode varies by model — `llama3.2` supports it, older models may not; LiteLLM may silently ignore `response_format` for unsupported Ollama models
   - Recommendation: In generator, wrap Ollama calls with a fallback: if response is not valid JSON, ask LiteLLM to retry with explicit prompt instructions. Flag as LOW confidence pending Phase 3 Ollama validation.

3. **Source chunk traceability per field (IDENTITY-02 detail)**
   - What we know: The user wants to see which chunks informed each field; `source_chunks_json` in SQLite can store this
   - What's unclear: The LLM does not natively attribute which chunks informed each field; this requires either asking the LLM to return source references or doing post-hoc semantic matching
   - Recommendation: Ask the LLM to return an optional `source_references` list alongside the identity fields, containing brief text quotes. Store as part of `source_chunks_json`. This is best-effort — the traceability is indicative, not strict.

---

## Validation Architecture

### Test Framework

| Property | Value |
|----------|-------|
| Framework | pytest (version from pyproject.toml dev deps) |
| Config file | `pyproject.toml` — `[tool.pytest.ini_options]` with `asyncio_mode = "auto"`, `testpaths = ["tests"]` |
| Quick run command | `uv run pytest tests/test_identity_generator.py tests/test_identity_store.py tests/test_identity_injector.py -x` |
| Full suite command | `uv run pytest tests/ -x` |

### Phase Requirements → Test Map

| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| IDENTITY-01 | `generate_identity()` returns `CompanyIdentity` with correct fields when LLM returns valid JSON | unit | `uv run pytest tests/test_identity_generator.py::test_generate_success -x` | Wave 0 |
| IDENTITY-01 | `generate_identity()` returns `LLM_ERROR` status when `litellm.completion` raises | unit | `uv run pytest tests/test_identity_generator.py::test_generate_llm_failure -x` | Wave 0 |
| IDENTITY-01 | `generate_identity()` returns `NO_DOCUMENTS` when ChromaDB collection is empty | unit | `uv run pytest tests/test_identity_generator.py::test_generate_no_documents -x` | Wave 0 |
| IDENTITY-01 | `generate_identity()` returns `VALIDATION_ERROR` when LLM returns malformed JSON | unit | `uv run pytest tests/test_identity_generator.py::test_generate_invalid_json -x` | Wave 0 |
| IDENTITY-02 | `approve_identity()` persists identity with `status='approved'` and version_num incremented | unit | `uv run pytest tests/test_identity_store.py::test_approve_increments_version -x` | Wave 0 |
| IDENTITY-02 | SQLite prunes to 3 approved versions after 4th approval | unit | `uv run pytest tests/test_identity_store.py::test_version_pruning -x` | Wave 0 |
| IDENTITY-02 | `compute_diff()` returns non-empty unified diff when fields change | unit | `uv run pytest tests/test_identity_store.py::test_diff_shows_changes -x` | Wave 0 |
| IDENTITY-02 | `revert_to_version()` restores an older approved version as active | unit | `uv run pytest tests/test_identity_store.py::test_revert -x` | Wave 0 |
| IDENTITY-03 | `inject_identity()` prepends identity prose as first message in list | unit | `uv run pytest tests/test_identity_injector.py::test_inject_prepends_system_message -x` | Wave 0 |
| IDENTITY-03 | `inject_identity()` raises when no approved identity exists | unit | `uv run pytest tests/test_identity_injector.py::test_inject_raises_without_approved -x` | Wave 0 |
| IDENTITY-03 | `render_prose()` output is a single non-empty paragraph, not YAML/JSON | unit | `uv run pytest tests/test_identity_injector.py::test_render_prose_format -x` | Wave 0 |

### Sampling Rate
- **Per task commit:** `uv run pytest tests/test_identity_generator.py tests/test_identity_store.py tests/test_identity_injector.py -x`
- **Per wave merge:** `uv run pytest tests/ -x`
- **Phase gate:** Full suite green before `/gsd:verify-work`

### Wave 0 Gaps

- [ ] `tests/test_identity_generator.py` — covers IDENTITY-01 (4 test functions)
- [ ] `tests/test_identity_store.py` — covers IDENTITY-02 (4 test functions)
- [ ] `tests/test_identity_injector.py` — covers IDENTITY-03 (3 test functions)
- [ ] `tests/conftest.py` additions — `tmp_identity_db` fixture (patches `_conn` singleton + uses `tmp_path`), `mock_llm_response` helper, `populated_chroma` fixture (in-memory collection with sample chunks)

No new framework install needed — pytest, pytest-asyncio already in `[project.optional-dependencies.dev]`.

---

## Sources

### Primary (HIGH confidence)
- Verified via `.venv/bin/python` interactive testing — LiteLLM 1.82.2 `completion()` signature (`response_format`, `max_tokens`, `api_key`, `base_url` params confirmed)
- Verified via `.venv/bin/python` interactive testing — Pydantic 2.12.5 `BaseModel`, `field_validator`, `model_dump_json()`, `model_validate()` all confirmed working
- Verified via `.venv/bin/python` interactive testing — SQLite 3.50.4 stdlib, WAL mode, `row_factory = sqlite3.Row`, version pruning query confirmed
- Verified via `.venv/bin/python` interactive testing — `difflib.unified_diff()` producing correct unified diff output confirmed
- `src/business_generator/ingestion/pipeline.py` — `IngestResult`/`IngestStatus` pattern (direct source for `IdentityResult`/`IdentityStatus`)
- `src/business_generator/ingestion/store.py` — singleton `get_client()` pattern (direct source for SQLite singleton)
- `src/business_generator/config.py` — `_PKG_ROOT` + `DB_PATH` pattern (direct source for `IDENTITY_DB_PATH` + `CONFIG_PATH`)
- `tests/test_web.py` — `patch(..., new_callable=AsyncMock)` pattern (direct source for LiteLLM mock strategy)

### Secondary (MEDIUM confidence)
- `pyproject.toml` — confirmed LiteLLM 1.82.2, Pydantic 2.12.5, pytest/pytest-asyncio in dev deps, tiktoken present
- `.venv/lib/python3.12/site-packages/litellm/main.py` grep — `response_format: Optional[Union[dict, Type[BaseModel]]]` signature confirmed

### Tertiary (LOW confidence)
- Ollama `response_format` JSON mode compatibility: untested locally — flagged in Open Questions #2

---

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH — all libraries verified in venv, no new deps needed
- Architecture: HIGH — all patterns verified via interactive testing and direct source code inspection
- Pitfalls: HIGH — pitfalls 1-5 verified via Python runtime; pitfall 6 (gitignore) needs manual check during Wave 0
- Validation architecture: HIGH — test framework confirmed working in Phase 1; command syntax verified against pyproject.toml

**Research date:** 2026-03-15
**Valid until:** 2026-04-15 (LiteLLM moves fast — verify provider-specific behavior if >30 days pass)
