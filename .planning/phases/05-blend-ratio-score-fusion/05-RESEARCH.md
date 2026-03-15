# Phase 5: Blend Ratio + Score Fusion — Research

**Researched:** 2026-03-15
**Domain:** ChromaDB dual-collection retrieval, alpha-weighted score fusion, Python dataclass patterns
**Confidence:** HIGH

---

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions

- **Retrieval library:** No LlamaIndex — query ChromaDB directly using `collection.query()`, consistent with every other module in the project.
- **Score fusion shape:** Pure function `fuse_scores(market_results, internal_results, alpha) → list[FusedChunk]` — stateless, trivially testable.
- **New subpackage:** `business_generator/retrieval/` — mirrors the existing `ingestion/` structure. Contains `score_fusion.py` and `query.py` at minimum.
- **Orchestrator scope:** Returns `FusedResult` object (fused chunks only) — does NOT call the LLM. Phase 6 builds the prompt and calls the LLM.
- **Proportional split:** Fetch `ceil(alpha × k)` from `market_data` and `ceil((1 - alpha) × k)` from `internal_docs`. Default k=10.
- **Skip zero-weight collection:** At alpha=0.0 skip `market_data` entirely; at alpha=1.0 skip `internal_docs` entirely. Required by success criteria.
- **Return type:** `FusedChunk` dataclass. Fields: `text`, `fused_score`, `source_collection`, `doc_id`, `metadata`.
- **Similarity conversion:** `similarity = 1 − distance` — ChromaDB returns cosine distance; converting yields similarity in [-1, 1].
- **Normalization inline:** No separate utility function; one-liner per result set inside `fuse_scores()`.
- **FusedChunk carries fused score only** — not raw per-collection scores. Source attribution via `source_collection` + `doc_id`.
- **Empty collection — one empty:** Auto-adjust alpha to draw 100% from populated collection AND surface a warning in `FusedResult.warnings: list[str]`.
- **Empty collection — both empty:** Raise `RetrievalError`. Analysis cannot proceed.
- **Collection status:** Expose `retrieval.get_collection_status() → dict` with `internal_docs_count` and `market_data_count`.
- **Warnings transport:** `FusedResult.warnings` (not Python logging).

### Claude's Discretion

- Tie-breaking strategy when two chunks have identical fused scores
- Exact field names and types within `FusedResult` beyond `chunks` and `warnings`
- Whether `get_collection_status()` lives in `retrieval/query.py` or a separate `retrieval/status.py`
- Internal implementation of `ceil()` rounding when proportional split yields fractional counts at intermediate alpha values (e.g., alpha=0.33 with k=10)

### Deferred Ideas (OUT OF SCOPE)

None — discussion stayed within phase scope.
</user_constraints>

---

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|-----------------|
| BLEND-01 | User can set a blend ratio (0–100%) between market signals and internal documents | Proportional split with `ceil(alpha × k)` directly reflects the ratio in the retrieved set; `get_collection_status()` enables UI to show availability state |
| BLEND-02 | Blend ratio is applied at retrieval time using alpha-weighted score fusion (`score = alpha × market_score + (1 - alpha) × internal_score`) — not as a prompt instruction | `fuse_scores()` pure function with `similarity = 1 − distance` conversion from ChromaDB cosine distance; alpha threading through `query.py` into `score_fusion.py` |
</phase_requirements>

---

## Summary

Phase 5 builds the retrieval backbone that makes the blend ratio a real retrieval control. Both ChromaDB collections (`internal_docs`, `market_data`) already exist with `hnsw:space=cosine` locked in Phase 1 and Phase 4 respectively. The core work is (1) a pure-function `fuse_scores()` that applies alpha-weighted combination of cosine similarities drawn from both collections, (2) a `query.py` orchestrator that manages proportional fetching and empty-collection fallback logic, and (3) a `get_collection_status()` utility for the Phase 7 dashboard.

ChromaDB's `collection.query()` returns distances (not similarities) where cosine distance = 0 means identical and theoretically up to 2 for opposite vectors. In practice with natural-language text corpora, distances stay in the 0–1 range, so `similarity = 1 − distance` yields values in [0, 1]. This one-liner is all the normalization needed.

The critical edge case in the proportional split is that `ceil(alpha × k) + ceil((1 − alpha) × k)` can exceed k by 1 at intermediate alpha values (verified: alpha=0.33, k=10 yields 4+7=11). The implementation must either (a) cap the final list to k after sorting by fused_score, or (b) accept k+1 results and let callers trim. The planner should choose one approach and state it explicitly.

**Primary recommendation:** Implement `business_generator/retrieval/score_fusion.py` (pure function) and `business_generator/retrieval/query.py` (ChromaDB orchestration + collection status) following the exact same `@dataclass` + warnings-list pattern as `IngestResult` and `FetchResult`. No new dependencies required.

---

## Standard Stack

### Core

| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| chromadb | 1.5.5 (pinned) | Both ChromaDB collections already exist here | Locked in Phase 1; all collections use `hnsw:space=cosine` |
| Python stdlib `math.ceil` | stdlib | Proportional split rounding | No external dependency |
| Python `dataclasses` | stdlib | `FusedChunk`, `FusedResult` types | Pattern established by `IngestResult`, `FetchResult` |

### Supporting

| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| `business_generator.ingestion.store` | internal | Import `get_or_create_internal_docs_collection()` and `get_or_create_market_data_collection()` | Phase 5 imports both; no changes to `store.py` needed |

### Alternatives Considered

| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| Direct ChromaDB query | LlamaIndex query engines | LlamaIndex adds a large dependency for no benefit here; user explicitly ruled it out |
| `math.ceil` split | Floor split | Floor would never exceed k but would under-fetch at intermediate alpha values; ceil over-fetches by 1 at most, which is easier to trim |

**Installation:** No new packages required. All dependencies already in `pyproject.toml`.

---

## Architecture Patterns

### Recommended Project Structure

```
src/business_generator/
├── retrieval/
│   ├── __init__.py        # exports: fuse_scores, FusedChunk, FusedResult, RetrievalError, query_fused, get_collection_status
│   ├── score_fusion.py    # pure function: fuse_scores(market_results, internal_results, alpha) → list[FusedChunk]
│   └── query.py           # ChromaDB orchestration: query_fused(question, alpha, k) → FusedResult; get_collection_status() → dict
```

### Pattern 1: FusedChunk and FusedResult Dataclasses

**What:** Mirror `IngestResult` / `FetchResult` — `@dataclass` with a warnings list and an optional error field.

**When to use:** All result types throughout the project follow this pattern. Phase 6 will import `FusedResult.chunks` directly.

**Example:**
```python
# Source: Established pattern from src/business_generator/ingestion/pipeline.py
from dataclasses import dataclass, field
from typing import Optional

@dataclass
class FusedChunk:
    text: str
    fused_score: float
    source_collection: str   # "internal_docs" or "market_data"
    doc_id: str
    metadata: dict

@dataclass
class FusedResult:
    chunks: list[FusedChunk] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    alpha_used: float = 0.5          # actual alpha after fallback adjustment
    market_chunks_count: int = 0
    internal_chunks_count: int = 0
```

### Pattern 2: Pure Function Score Fusion

**What:** `fuse_scores()` is a stateless function with no ChromaDB calls inside it — takes raw query results as dicts, returns sorted `list[FusedChunk]`.

**When to use:** Keeps the computation separately unit-testable without a real ChromaDB instance.

**Example:**
```python
# Source: Derived from CONTEXT.md locked decisions + ChromaDB query() return structure
import math

def fuse_scores(
    market_results: dict,    # ChromaDB QueryResult dict for market_data collection
    internal_results: dict,  # ChromaDB QueryResult dict for internal_docs collection
    alpha: float,
) -> list[FusedChunk]:
    chunks: list[FusedChunk] = []

    # Market results — index 0 because query() wraps in outer list (batch API)
    for i, doc_id in enumerate(market_results["ids"][0]):
        distance = market_results["distances"][0][i]
        similarity = 1.0 - distance
        score = alpha * similarity  # internal weight is 0 for market-only chunks
        chunks.append(FusedChunk(
            text=market_results["documents"][0][i],
            fused_score=score,
            source_collection="market_data",
            doc_id=doc_id,
            metadata=market_results["metadatas"][0][i],
        ))

    # Internal results
    for i, doc_id in enumerate(internal_results["ids"][0]):
        distance = internal_results["distances"][0][i]
        similarity = 1.0 - distance
        score = (1.0 - alpha) * similarity
        chunks.append(FusedChunk(
            text=internal_results["documents"][0][i],
            fused_score=score,
            source_collection="internal_docs",
            doc_id=doc_id,
            metadata=internal_results["metadatas"][0][i],
        ))

    # Sort descending by fused_score; stable sort preserves insertion order for ties
    chunks.sort(key=lambda c: c.fused_score, reverse=True)
    return chunks
```

**Note on scoring:** The formula above applies `alpha * similarity` for market and `(1 - alpha) * internal_similarity` per chunk independently. This diverges slightly from the REQUIREMENTS.md formula `score = alpha × market_score + (1 - alpha) × internal_score` which implies a single chunk can have both scores. Because the proportional split retrieves distinct chunks per collection (no overlap), each chunk's "other collection score" is effectively 0. The result is equivalent to the formula for the retrieved set.

### Pattern 3: Proportional Split with Extremes Guard

**What:** Compute `market_n` and `internal_n` via `ceil`, skip collections with weight 0.

**When to use:** Every `query_fused()` call.

**Example:**
```python
import math

def _compute_split(alpha: float, k: int) -> tuple[int, int]:
    """Return (market_n, internal_n). At extremes, one is 0 (skip that collection)."""
    if alpha == 0.0:
        return 0, k
    if alpha == 1.0:
        return k, 0
    return math.ceil(alpha * k), math.ceil((1.0 - alpha) * k)
```

**Critical:** At intermediate alpha (e.g., 0.33), ceil gives 4+7=11 for k=10. After `fuse_scores()` sorts all chunks by `fused_score`, trim to `k` with `chunks[:k]` before returning in `FusedResult`. This is the planner's decision to make explicit in the plan.

### Pattern 4: Empty Collection Fallback

**What:** Check `collection.count()` before querying; auto-adjust alpha and add to `FusedResult.warnings`.

**When to use:** Inside `query_fused()` before calling `collection.query()`.

**Example:**
```python
class RetrievalError(Exception):
    """Raised when no chunks can be retrieved (both collections empty)."""

def query_fused(question: str, alpha: float = 0.5, k: int = 10) -> FusedResult:
    market_col = get_or_create_market_data_collection()
    internal_col = get_or_create_internal_docs_collection()

    market_count = market_col.count()
    internal_count = internal_col.count()
    warnings = []
    effective_alpha = alpha

    if market_count == 0 and internal_count == 0:
        raise RetrievalError("Both collections are empty — nothing to retrieve.")

    if market_count == 0 and effective_alpha > 0.0:
        warnings.append(
            f"market_data collection is empty; alpha adjusted from {alpha} to 0.0. "
            "Run market data fetch first."
        )
        effective_alpha = 0.0

    if internal_count == 0 and effective_alpha < 1.0:
        warnings.append(
            f"internal_docs collection is empty; alpha adjusted from {alpha} to 1.0. "
            "Upload internal documents first."
        )
        effective_alpha = 1.0

    market_n, internal_n = _compute_split(effective_alpha, k)
    # ... query ChromaDB, call fuse_scores(), trim to k, return FusedResult
```

### Pattern 5: Thin Facade `__init__.py`

**What:** `retrieval/__init__.py` re-exports all public symbols. Downstream code imports from `business_generator.retrieval`, not submodules.

**When to use:** Mirrors `ingestion/__init__.py`, `identity/__init__.py` pattern.

**Example:**
```python
# src/business_generator/retrieval/__init__.py
from business_generator.retrieval.score_fusion import fuse_scores, FusedChunk, FusedResult
from business_generator.retrieval.query import query_fused, get_collection_status, RetrievalError

__all__ = [
    "fuse_scores", "FusedChunk", "FusedResult",
    "query_fused", "get_collection_status", "RetrievalError",
]
```

### Anti-Patterns to Avoid

- **Putting ChromaDB calls inside `fuse_scores()`:** Breaks unit testability. `fuse_scores()` must be a pure function that receives query result dicts as arguments.
- **Using Python `logging` for empty-collection warnings:** All anomalies surface in `FusedResult.warnings` so Phase 6 and Phase 7 can render them without log parsing.
- **Querying a zero-weight collection:** At alpha=0.0, do not call `market_col.query()` at all — the success criteria requires exclusively internal chunks verifiable in the source panel.
- **Returning more than k chunks:** After sorting, trim to `chunks[:k]` before building `FusedResult`.
- **None values in metadata:** ChromaDB raises `ValueError` on None metadata values. Confirmed pitfall from Phase 1 and Phase 4.

---

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Similarity computation | Custom embedding distance function | `similarity = 1 − distance` from ChromaDB's returned distances | ChromaDB already computed cosine distance; one subtraction is all that's needed |
| Collection existence check | Custom collection probe | `collection.count()` | ChromaDB returns 0 for empty collections; querying empty collection returns empty lists (no error thrown) |
| Proportional rounding | Custom rounding logic | `math.ceil` from stdlib | Already tested and handles all edge cases |

**Key insight:** ChromaDB's query API handles nearly everything — distance computation, embedding, nearest-neighbor search. Phase 5's job is to wire two calls together with a weighting formula, not to build retrieval infrastructure.

---

## Common Pitfalls

### Pitfall 1: ChromaDB Query Returns Nested Lists (Batch API)

**What goes wrong:** `collection.query()` returns `{"ids": [["id1", "id2"]], "distances": [[0.3, 0.5]], ...}` — note the outer list. A single-query call wraps results in `result["ids"][0]`, not `result["ids"]`. Accessing `result["ids"]` directly yields a list-of-lists.

**Why it happens:** ChromaDB supports batch queries (multiple `query_texts` at once). The result is always batched even for a single query.

**How to avoid:** Always index with `[0]`: `result["ids"][0]`, `result["distances"][0]`, `result["documents"][0]`, `result["metadatas"][0]`.

**Warning signs:** Getting a list of lists instead of strings when iterating results.

### Pitfall 2: ceil() Over-Fetches at Intermediate Alpha

**What goes wrong:** `math.ceil(0.33 * 10) + math.ceil(0.67 * 10)` = `ceil(3.3) + ceil(6.7)` = `4 + 7` = `11` — one more than k=10.

**Why it happens:** ceil rounds up both sides independently. The rounding errors accumulate.

**How to avoid:** After `fuse_scores()` sorts all chunks by `fused_score` descending, trim to `chunks[:k]` before populating `FusedResult.chunks`.

**Warning signs:** `len(FusedResult.chunks)` > k at intermediate alpha values.

### Pitfall 3: Querying Empty Collection Silently Returns Empty Results

**What goes wrong:** If `collection.count()` is not checked first and a collection is empty, `collection.query()` returns `{"ids": [[]], "distances": [[]], ...}` with no error. The caller may not notice, especially at alpha=0.5 where both collections should contribute.

**Why it happens:** ChromaDB treats "no results matching the query" the same as "collection is empty" — both yield empty lists.

**How to avoid:** Always call `collection.count()` before querying to detect the empty-collection case and apply fallback logic. Verified empirically: `EphemeralClient` collection with 0 items returns count=0 and query returns `{"ids": [[]], ...}`.

**Warning signs:** `FusedResult.chunks` is unexpectedly empty with no warning.

### Pitfall 4: ChromaDB Metadata Cannot Contain None

**What goes wrong:** `collection.add(metadatas=[{"key": None}])` raises `ValueError`. This applies to `fuse_scores()` when it passes through `metadata` from the ChromaDB query result into `FusedChunk.metadata`.

**Why it happens:** ChromaDB enforces that all metadata values are `str | int | float | bool`. Established pitfall from Phase 1 (01-01) and Phase 4 (04-02).

**How to avoid:** `FusedChunk.metadata` receives the metadata dict from ChromaDB — which was already validated at storage time. No extra sanitization needed in `fuse_scores()`. However, if `metadata` is passed downstream and modified, preserve the no-None invariant.

### Pitfall 5: Cosine Distance Range Assumption

**What goes wrong:** Assuming cosine distance is always in [0, 1] when the true theoretical range is [0, 2]. For anti-correlated documents, `similarity = 1 − distance` can go negative (below 0). In practice with natural-language corpora using `all-MiniLM-L6-v2`, distances stay in [0, 1], but negative fused scores are arithmetically valid and sort correctly.

**Why it happens:** Cosine similarity in [-1, 1] maps to distance in [0, 2]. The `1 − distance` formula produces similarities in [-1, 1].

**How to avoid:** Do not clamp to [0, 1]. Negative similarities just mean the chunk is anti-correlated to the query — sorting descending by fused_score still produces the correct ranking. Clamping would distort relative ordering.

---

## Code Examples

Verified patterns from official ChromaDB API (confirmed via live ChromaDB 1.5.5):

### ChromaDB collection.query() Return Structure

```python
# Source: Verified empirically against chromadb==1.5.5 installed in this project
result = collection.query(
    query_texts=["company revenue analysis"],
    n_results=5,
    include=["documents", "metadatas", "distances"],
)
# result shape:
# {
#   "ids": [["id1", "id2", ...]],          # outer list = batch index
#   "documents": [["text1", "text2", ...]],
#   "metadatas": [[{"key": "val"}, ...]],
#   "distances": [[0.37, 0.57, ...]],       # cosine distance, 0=identical
#   "embeddings": None,                     # not included unless requested
# }

# Access for single query:
ids = result["ids"][0]
documents = result["documents"][0]
distances = result["distances"][0]
metadatas = result["metadatas"][0]
```

### collection.count() for Status Check

```python
# Source: Verified empirically — returns int, 0 for empty collection
internal_col = get_or_create_internal_docs_collection()
market_col = get_or_create_market_data_collection()

status = {
    "internal_docs_count": internal_col.count(),
    "market_data_count": market_col.count(),
}
```

### Empty Collection Query Returns Gracefully

```python
# Source: Verified empirically — no exception raised
# Empty collection query result: {"ids": [[]], "distances": [[]], "documents": [[]], ...}
# Safe to iterate: for i, doc_id in enumerate(result["ids"][0]): ... (zero iterations)
```

### Proportional Split

```python
# Source: Derived from CONTEXT.md locked decisions + verified with math.ceil
import math

def _compute_split(alpha: float, k: int) -> tuple[int, int]:
    if alpha == 0.0:
        return 0, k
    if alpha == 1.0:
        return k, 0
    return math.ceil(alpha * k), math.ceil((1.0 - alpha) * k)

# Results (verified):
# alpha=0.0,  k=10 → (0, 10)   ← skip market_data entirely
# alpha=1.0,  k=10 → (10, 0)   ← skip internal_docs entirely
# alpha=0.7,  k=10 → (7, 4)    ← sum=11, trim to 10 after sort
# alpha=0.33, k=10 → (4, 7)    ← sum=11, trim to 10 after sort
# alpha=0.5,  k=10 → (5, 5)    ← sum=10, no trim needed
```

---

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| Prompt-weighted retrieval ("give 70% weight to market data in your answer") | Alpha-weighted retrieval at query time (proportional split + score fusion) | This phase | Verifiable, measurable source distribution; not dependent on LLM compliance |
| Reciprocal Rank Fusion (RRF) for multi-collection | Direct cosine similarity fusion | Design decision | RRF is useful when score scales differ between collections; both collections use identical `hnsw:space=cosine` so direct similarity comparison is valid |

**Deprecated/outdated for this stack:**

- **LlamaIndex query engine wrappers**: Not introduced. Direct `collection.query()` is simpler and consistent with the existing codebase.
- **Cross-encoder reranking**: v2 requirement (QUAL-01), explicitly out of scope for Phase 5.

---

## Open Questions

1. **ceil over-fetch trim policy**
   - What we know: `ceil(alpha × k) + ceil((1 − alpha) × k)` can exceed k by 1 at intermediate alpha values.
   - What's unclear: The planner must choose between (a) trim `chunks[:k]` after sort (simplest, occasionally loses one chunk) or (b) return k+1 chunks and document that behavior.
   - Recommendation: Use `chunks[:k]` trim after sorting. Dropping the 11th chunk is correct behavior — it has the lowest fused_score and the caller expects exactly k results.

2. **FusedResult field set beyond `chunks` and `warnings`**
   - What we know: CONTEXT.md marks exact `FusedResult` fields beyond `chunks` and `warnings` as Claude's discretion.
   - What's unclear: Phase 6 will need to inspect chunk distribution. Recommendation: include `alpha_used: float`, `market_chunks_count: int`, `internal_chunks_count: int` as diagnostic fields.
   - Recommendation: Add these three fields as defaults. Phase 7 dashboard can surface them in the source panel without parsing chunks.

3. **`get_collection_status()` placement**
   - What we know: CONTEXT.md marks this as Claude's discretion (in `query.py` or a separate `status.py`).
   - What's unclear: Whether Phase 7 imports it standalone or always via the query path.
   - Recommendation: Place in `query.py` since it accesses the same ChromaDB client. Keeps the subpackage surface at two files (`score_fusion.py`, `query.py`). Revisit if `query.py` grows unwieldy.

---

## Validation Architecture

> `workflow.nyquist_validation` is `true` in `.planning/config.json` — section included.

### Test Framework

| Property | Value |
|----------|-------|
| Framework | pytest (installed, `[dev]` extras in `pyproject.toml`) |
| Config file | `pyproject.toml` — `[tool.pytest.ini_options]` with `asyncio_mode = "auto"` |
| Quick run command | `pytest tests/test_retrieval.py -x` |
| Full suite command | `pytest tests/ -x` |

### Phase Requirements → Test Map

| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| BLEND-01 | alpha=0.0 returns only internal_docs chunks | unit | `pytest tests/test_retrieval.py::test_alpha_zero_returns_only_internal -x` | ❌ Wave 0 |
| BLEND-01 | alpha=1.0 returns only market_data chunks | unit | `pytest tests/test_retrieval.py::test_alpha_one_returns_only_market -x` | ❌ Wave 0 |
| BLEND-01 | alpha=0.7 returns approximately 70% market chunks | unit | `pytest tests/test_retrieval.py::test_alpha_70_proportional_split -x` | ❌ Wave 0 |
| BLEND-01 | get_collection_status() returns correct counts | unit | `pytest tests/test_retrieval.py::test_get_collection_status -x` | ❌ Wave 0 |
| BLEND-02 | fuse_scores() computes alpha * similarity correctly | unit | `pytest tests/test_retrieval.py::test_fuse_scores_formula -x` | ❌ Wave 0 |
| BLEND-02 | fuse_scores() is sorted descending by fused_score | unit | `pytest tests/test_retrieval.py::test_fuse_scores_sorted -x` | ❌ Wave 0 |
| BLEND-02 | Empty market_data triggers warning + alpha fallback | unit | `pytest tests/test_retrieval.py::test_empty_market_fallback -x` | ❌ Wave 0 |
| BLEND-02 | Both empty raises RetrievalError | unit | `pytest tests/test_retrieval.py::test_both_empty_raises -x` | ❌ Wave 0 |
| BLEND-02 | FusedResult.chunks length <= k after over-fetch trim | unit | `pytest tests/test_retrieval.py::test_chunk_count_trimmed_to_k -x` | ❌ Wave 0 |

### Sampling Rate

- **Per task commit:** `pytest tests/test_retrieval.py -x`
- **Per wave merge:** `pytest tests/ -x`
- **Phase gate:** Full suite green before `/gsd:verify-work`

### Wave 0 Gaps

- [ ] `tests/test_retrieval.py` — covers all BLEND-01 and BLEND-02 behaviors above
- [ ] `conftest.py` additions — `market_data` fixture parallel to existing `internal_docs` fixture; `chroma_dual_collections` fixture providing both collections pre-populated for integration-style unit tests

No framework install needed — pytest already in `pyproject.toml` dev extras.

---

## Sources

### Primary (HIGH confidence)

- ChromaDB 1.5.5 — installed in project; `collection.query()` return structure, `collection.count()` behavior, empty collection behavior all verified empirically with live Python calls
- `src/business_generator/ingestion/store.py` — `get_or_create_internal_docs_collection()`, `get_or_create_market_data_collection()` signatures and cosine metadata confirmed by direct file read
- `src/business_generator/ingestion/pipeline.py` — `@dataclass` + `IngestStatus` + `warnings` pattern — direct file read
- `src/business_generator/fetchers/base.py` — `FetchResult`/`FetchStatus` pattern — direct file read
- `src/business_generator/analyzer.py` — `Analyzer(blend_ratio=0.5)` stub; `analyze()` raises `NotImplementedError` pending Phase 8
- `pyproject.toml` — dependency versions, pytest configuration confirmed by direct file read
- `tests/conftest.py` — existing test fixtures (`tmp_chroma_client`, `internal_docs`, `EphemeralClient.reset()` pattern) confirmed by direct file read
- `.planning/phases/05-blend-ratio-score-fusion/05-CONTEXT.md` — all locked decisions

### Secondary (MEDIUM confidence)

- `math.ceil` behavior at all alpha/k combinations — verified empirically via Python shell

### Tertiary (LOW confidence)

- None — all claims are backed by code inspection or live verification.

---

## Metadata

**Confidence breakdown:**

- Standard stack: HIGH — all dependencies already pinned and installed; no new libraries
- Architecture: HIGH — patterns directly derived from existing project code (IngestResult, FetchResult, ingestion/manager.py) and empirically verified ChromaDB behavior
- Pitfalls: HIGH — ChromaDB batch-API indexing, ceil over-fetch, empty collection, and None metadata all verified empirically; cosine distance range confirmed by live query

**Research date:** 2026-03-15
**Valid until:** 2026-04-15 (chromadb API is stable; cosine distance math does not change)
