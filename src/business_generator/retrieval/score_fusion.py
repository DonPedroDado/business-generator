"""Score fusion for alpha-weighted dual-collection retrieval.

Pure functions only — no ChromaDB calls. Receives raw query result dicts
from query.py and computes fused scores inline.
"""
from __future__ import annotations
import math
from dataclasses import dataclass, field


class RetrievalError(Exception):
    """Raised when no chunks can be retrieved (both collections empty)."""


@dataclass
class FusedChunk:
    text: str
    fused_score: float
    source_collection: str   # "internal_docs" or "market_data"
    doc_id: str
    metadata: dict           # passthrough from ChromaDB; no None values (validated at storage)


@dataclass
class FusedResult:
    chunks: list[FusedChunk] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    alpha_used: float = 0.5               # actual alpha after any fallback adjustment
    market_chunks_count: int = 0          # number of market_data chunks in result
    internal_chunks_count: int = 0        # number of internal_docs chunks in result


def _compute_split(alpha: float, k: int) -> tuple[int, int]:
    """Return (market_n, internal_n). At extremes, one side is 0 (skip that collection)."""
    if alpha == 0.0:
        return 0, k
    if alpha == 1.0:
        return k, 0
    return math.ceil(alpha * k), math.ceil((1.0 - alpha) * k)


def fuse_scores(
    market_results: dict,
    internal_results: dict,
    alpha: float,
    k: int = 10,
) -> list[FusedChunk]:
    """Compute alpha-weighted fused scores from two ChromaDB query result dicts.

    Args:
        market_results: ChromaDB QueryResult dict for market_data collection.
                        May be empty dict {} if market was skipped.
        internal_results: ChromaDB QueryResult dict for internal_docs collection.
                          May be empty dict {} if internal was skipped.
        alpha: Weight for market data (0.0 = all internal, 1.0 = all market).
        k: Maximum number of chunks to return. Result is trimmed to k after sorting.

    Returns:
        List of FusedChunk sorted descending by fused_score, length <= k.
        Negative fused_scores are valid (anti-correlated chunks) — not clamped.
    """
    chunks: list[FusedChunk] = []

    # Market results — index [0] because ChromaDB batch API always wraps in outer list
    market_ids = (market_results.get("ids") or [[]])[0]
    market_docs = (market_results.get("documents") or [[]])[0]
    market_distances = (market_results.get("distances") or [[]])[0]
    market_metadatas = (market_results.get("metadatas") or [[]])[0]

    for i, doc_id in enumerate(market_ids):
        distance = market_distances[i]
        similarity = 1.0 - distance   # cosine distance → similarity; may be negative
        score = alpha * similarity
        chunks.append(FusedChunk(
            text=market_docs[i],
            fused_score=score,
            source_collection="market_data",
            doc_id=doc_id,
            metadata=market_metadatas[i],
        ))

    # Internal results
    internal_ids = (internal_results.get("ids") or [[]])[0]
    internal_docs = (internal_results.get("documents") or [[]])[0]
    internal_distances = (internal_results.get("distances") or [[]])[0]
    internal_metadatas = (internal_results.get("metadatas") or [[]])[0]

    for i, doc_id in enumerate(internal_ids):
        distance = internal_distances[i]
        similarity = 1.0 - distance
        score = (1.0 - alpha) * similarity
        chunks.append(FusedChunk(
            text=internal_docs[i],
            fused_score=score,
            source_collection="internal_docs",
            doc_id=doc_id,
            metadata=internal_metadatas[i],
        ))

    # Sort descending; Python sort is stable → insertion order preserved for ties
    chunks.sort(key=lambda c: c.fused_score, reverse=True)

    # Trim to k — ceil can over-fetch by 1 at intermediate alpha values
    return chunks[:k]
