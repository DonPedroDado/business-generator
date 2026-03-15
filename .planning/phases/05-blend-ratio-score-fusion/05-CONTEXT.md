# Phase 5: Blend Ratio + Score Fusion - Context

**Gathered:** 2026-03-15
**Status:** Ready for planning

<domain>
## Phase Boundary

Build the score fusion engine that makes the blend ratio slider function as an actual retrieval control — not a prompt instruction. Both ChromaDB collections (`internal_docs`, `market_data`) already exist with `hnsw:space=cosine` locked. This phase wires them together with alpha-weighted score fusion and exposes the result as a ranked list of `FusedChunk` objects. The LLM call itself belongs to Phase 6 (report generation) — Phase 5 delivers the retrieval layer only.

</domain>

<decisions>
## Implementation Decisions

### Retrieval library
- **No LlamaIndex** — query ChromaDB directly using `collection.query()`, consistent with every other module in the project. LlamaIndex is not introduced as a dependency.
- Score fusion implemented as a **pure function**: `fuse_scores(market_results, internal_results, alpha) → list[FusedChunk]` — stateless, trivially testable, consistent with how the chunker and keyword extractor work.
- New **`business_generator/retrieval/`** subpackage — mirrors the existing `ingestion/` structure and clearly separates retrieval from storage concerns. Contains `score_fusion.py` and `query.py` at minimum.
- Orchestrator returns **fused chunks only** (a `FusedResult` object) — it does NOT call the LLM. Phase 6 (report generation) builds the prompt and calls the LLM using the ranked chunks. Clean separation between retrieval and generation.

### Retrieval shape
- **Proportional split**: fetch `ceil(alpha × k)` from `market_data` and `ceil((1 - alpha) × k)` from `internal_docs`. At alpha=0.7 with k=10 → 7 market chunks + 3 internal chunks. The ratio is directly reflected in the retrieved set.
- **Default k=10** total chunks fed into LLM context. Manageable for most models, consistent with RAG conventions, easy to visually verify the ratio.
- **Skip the zero-weight collection entirely** at the extremes: at alpha=0.0, `market_data` is not queried at all; at alpha=1.0, `internal_docs` is not queried. This is required by the success criteria ("0% market → exclusively internal chunks — verifiable in source panel").
- Return type: **`FusedChunk` dataclass** — consistent with `FetchResult`/`IngestResult` pattern. Fields: `text`, `fused_score`, `source_collection`, `doc_id`, `metadata`.

### Score normalization
- **`similarity = 1 − distance`** — ChromaDB returns cosine distance (0=identical, 2=opposite); converting with `1 − distance` yields similarity in range [-1, 1] where 1.0=perfect match. Simple, interpretable, no batch-level state.
- Normalization is **inline in `fuse_scores()`** — it's a one-liner per result set; no need for a separate utility function.
- `FusedChunk` carries **fused score only** (not raw per-collection scores). Source attribution comes from `source_collection` + `doc_id` fields, not from scores. Phase 6 sorts by `fused_score` descending.
- **Tie-breaking**: Claude's discretion — stable sort by insertion order is acceptable.

### Empty collection fallback
- **One collection empty** → auto-adjust alpha to draw 100% from the populated collection AND surface a warning. Warnings travel in `FusedResult.warnings: list[str]` so Phase 6 can render them in the report header. Analysis always completes.
- **Both collections empty** → raise `RetrievalError`. Nothing to retrieve — analysis cannot proceed. Consistent with Phase 4's rule: the only hard block is zero sources returning data.
- **Collection status**: expose `retrieval.get_collection_status() → dict` with `internal_docs_count` and `market_data_count`. Phase 7 dashboard calls this at page load (not bundled into the query path) to show "no docs indexed" state before the user submits a question.
- Warnings in `FusedResult.warnings` (not Python logging) — Phase 6 and Phase 7 can surface them without parsing logs.

### Claude's Discretion
- Tie-breaking strategy when two chunks have identical fused scores
- Exact field names and types within `FusedResult` beyond `chunks` and `warnings`
- Whether `get_collection_status()` lives in `retrieval/query.py` or a separate `retrieval/status.py`
- Internal implementation of `ceil()` rounding when proportional split yields fractional counts at intermediate alpha values (e.g., alpha=0.33 with k=10)

</decisions>

<specifics>
## Specific Ideas

- The "skip the zero-weight collection entirely" decision is intentional and load-bearing for the success criteria: the verifier will check that alpha=0.0 returns exclusively internal chunks with zero market chunks in the retrieved set.
- `FusedResult.warnings` is the right transport for fallback notices — consistent with the "no silent failures" principle running throughout the project (Phase 1 scanned PDF detection, Phase 4 source-status table in report header).
- `retrieval.get_collection_status()` follows the thin-facade pattern established in `identity/manager.py` — thin public surface, delegates to ChromaDB internals.

</specifics>

<code_context>
## Existing Code Insights

### Reusable Assets
- `src/business_generator/ingestion/store.py` — `get_or_create_internal_docs_collection()` and `get_or_create_market_data_collection()` already exist with `hnsw:space=cosine`. Phase 5 imports both from this module — no changes needed to store.py.
- `src/business_generator/ingestion/pipeline.py` — `IngestResult`/`IngestStatus` dataclass pattern. `FusedChunk` and `FusedResult` should follow the same `@dataclass` + `Enum` (or `list`) approach.
- `src/business_generator/fetchers/base.py` — `FetchResult`/`FetchStatus` pattern — same convention, another reference for `FusedChunk` field design.
- `src/business_generator/analyzer.py` — `Analyzer(blend_ratio=0.5)` already accepts alpha at construction; Phase 5's query orchestrator receives this value and passes it to `fuse_scores()`.

### Established Patterns
- **Result types as dataclasses**: `@dataclass` + status or warnings field — apply to `FusedChunk` and `FusedResult`
- **Pure functions for computation**: keyword_extractor, chunker — `fuse_scores()` follows this pattern
- **Thin facade managers**: `identity/manager.py`, `ingestion/manager.py` — the retrieval query module should be equally thin; no business logic, only orchestration
- **No silent failures**: every anomaly surfaces in the result object or raises — `FusedResult.warnings` + `RetrievalError` honor this

### Integration Points
- `business_generator/retrieval/` → imported by `Analyzer.analyze()` in Phase 8 (the stub already exists in `analyzer.py`)
- `store.py` → Phase 5 imports `get_or_create_internal_docs_collection()` and `get_or_create_market_data_collection()` — both already return cosine-distance collections
- Phase 6 (report generation) receives `FusedResult.chunks: list[FusedChunk]` and builds the LLM prompt from them — `FusedChunk.text`, `.source_collection`, `.doc_id`, and `.metadata` are the fields Phase 6 will use for citation grounding
- Phase 7 dashboard calls `retrieval.get_collection_status()` at page load for "no docs indexed" state management

</code_context>

<deferred>
## Deferred Ideas

None — discussion stayed within phase scope.

</deferred>

---

*Phase: 05-blend-ratio-score-fusion*
*Context gathered: 2026-03-15*
