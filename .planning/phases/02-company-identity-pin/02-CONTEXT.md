# Phase 2: Company Identity Pin - Context

**Gathered:** 2026-03-15
**Status:** Ready for planning

<domain>
## Phase Boundary

Auto-generate a company identity summary from indexed internal documents, let the user review/edit/approve it, persist the approved version to SQLite, and inject it as an immutable prefix in every LLM prompt. Regeneration is manual. The identity pin is the core product safety mechanism — no analysis runs without an approved identity.

</domain>

<decisions>
## Implementation Decisions

### Summary structure
- Structured fields, not free-form prose: `company_name`, `industry`, `core_products` (list), `differentiators` (list), `strategic_priorities` (list), plus an optional `additional_context` free-text field for things the LLM can't infer (e.g., "just closed Series B", "avoid US expansion recommendations")
- All five fields are included in the Pydantic `CompanyIdentity` model
- When injected into LLM prompts, the structured fields are rendered as a natural-language prose paragraph (not YAML/JSON) — LLMs parse prose more naturally in system prompts

### Regeneration policy
- Generation is **only triggered by explicit user request** — never automatic, never triggered by ingesting new documents
- If no documents are ingested yet, fail with a clear error: "No documents ingested yet"
- When the user regenerates over an existing approved identity, **show a diff** between old and new — user must explicitly approve the new version before the pin is updated
- SQLite keeps the **last 3 approved versions** so the user can revert if a regeneration produces a worse result

### Edit & approve UX
- **Field-by-field editing**: each Pydantic field is independently editable — users correct only what's wrong
- **Explicit "Approve & Pin" action** required — editing alone does not update the active pin. No analysis runs with a draft/unapproved identity
- **Source chunk traceability**: the identity panel shows which ingested document chunks were used to generate each field, so users can verify accuracy before approving (consistent with the citation-first philosophy throughout the product)

### LLM bootstrapping (Phase 2 → Phase 3 bridge)
- Phase 2 reads LLM config from `data/config.json` (same `data/` directory as ChromaDB) using the same env-var + config-file pattern Phase 3 will formally build on top of
- Minimum config for Phase 2: `provider` (openai/anthropic/mistral), `model`, `api_key` — temperature and other params use locked defaults
- If the LLM call fails (bad API key, no network): clear error message, nothing saved, no partial identity persisted
- No throwaway code — Phase 3 extends this config schema, it does not replace it

### Claude's Discretion
- Exact SQLite schema column names and migration strategy
- Pydantic field validation rules (e.g., max list length for products/differentiators)
- Prose template used to render structured fields → prompt paragraph
- Version history pruning strategy (keep last 3 by timestamp)

</decisions>

<specifics>
## Specific Ideas

- The "Approve & Pin" metaphor is intentional — users should feel that pinning is a deliberate act, not an accident
- Source chunk traceability per field is important for trust — same principle as citation grounding in Phase 6
- `data/config.json` keeps all persistent state (ChromaDB + identity + LLM config) in one place, clean for local-first distribution

</specifics>

<code_context>
## Existing Code Insights

### Reusable Assets
- `src/business_generator/config.py` — `DB_PATH` resolves to `data/chroma_db/`. Config file should live at `data/config.json` (same parent)
- `src/business_generator/ingestion/store.py` — `get_client()` singleton pattern and `list_documents()` are direct references for how to build the identity SQLite store (singleton connection, clean CRUD)
- `src/business_generator/ingestion/pipeline.py` — `IngestResult` / `IngestStatus` pattern establishes the project convention for structured result types; `IdentityResult` should follow the same dataclass-with-status pattern
- `src/business_generator/ingestion/manager.py` — `ingest()` dispatcher is the public API entry point; identity generation will be called after ingestion from here (or explicitly by the user)

### Established Patterns
- **Result types as dataclasses**: `IngestResult` uses `@dataclass` + `IngestStatus` enum — follow same pattern for identity operations
- **Singleton resource clients**: `get_client()` in store.py — SQLite connection for identity store should use the same pattern
- **No None in metadata**: ChromaDB metadata rule from store.py — apply same discipline to SQLite inserts
- **Config via `pathlib.Path`**: `DB_PATH` uses Path-relative resolution from `__file__` — use the same for `CONFIG_PATH`

### Integration Points
- `src/business_generator/ingestion/manager.py` — identity generation can be triggered post-ingest or standalone; the manager is the natural call site
- `src/business_generator/config.py` — add `IDENTITY_DB_PATH` and `CONFIG_PATH` constants here alongside `DB_PATH`
- ChromaDB `internal_docs` collection — identity generation queries this collection to retrieve chunks for summarization

</code_context>

<deferred>
## Deferred Ideas

None — discussion stayed within phase scope.

</deferred>

---

*Phase: 02-company-identity-pin*
*Context gathered: 2026-03-15*
