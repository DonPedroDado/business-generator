"""ChromaDB orchestration for dual-collection alpha-weighted retrieval.

All ChromaDB calls live here. fuse_scores() remains a pure function.
"""
from __future__ import annotations

from business_generator.ingestion.store import (
    get_or_create_internal_docs_collection,
    get_or_create_market_data_collection,
)
from business_generator.retrieval.score_fusion import (
    FusedResult,
    RetrievalError,
    _compute_split,
    fuse_scores,
)


def get_collection_status() -> dict:
    """Return document counts for both ChromaDB collections.

    Called by Phase 7 dashboard at page load to detect empty-collection state
    before the user submits a question.

    Returns:
        {"internal_docs_count": int, "market_data_count": int}
    """
    internal_col = get_or_create_internal_docs_collection()
    market_col = get_or_create_market_data_collection()
    return {
        "internal_docs_count": internal_col.count(),
        "market_data_count": market_col.count(),
    }


def query_fused(
    question: str,
    alpha: float = 0.5,
    k: int = 10,
) -> FusedResult:
    """Query both ChromaDB collections with alpha-weighted proportional split.

    Args:
        question: Natural language query string — embedded by ChromaDB.
        alpha: Weight for market data (0.0 = all internal, 1.0 = all market).
               Clamped to [0.0, 1.0].
        k: Total number of chunks to return. Default 10.

    Returns:
        FusedResult with sorted chunks, warnings, alpha_used, and chunk counts.

    Raises:
        RetrievalError: If both collections are empty — analysis cannot proceed.
    """
    alpha = max(0.0, min(1.0, alpha))  # clamp to valid range

    internal_col = get_or_create_internal_docs_collection()
    market_col = get_or_create_market_data_collection()

    internal_count = internal_col.count()
    market_count = market_col.count()

    warnings: list[str] = []
    effective_alpha = alpha

    # Both empty — analysis cannot proceed
    if internal_count == 0 and market_count == 0:
        raise RetrievalError(
            "Both collections are empty — nothing to retrieve. "
            "Upload internal documents and run market data fetch first."
        )

    # Auto-adjust alpha when one collection is empty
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

    # Query only the collections with non-zero weight
    # CRITICAL: at alpha=0.0 market_n==0 — do NOT query market_data at all
    market_results: dict = {}
    if market_n > 0:
        market_results = market_col.query(
            query_texts=[question],
            n_results=min(market_n, market_count),  # cannot request more than count
            include=["documents", "metadatas", "distances"],
        )

    internal_results: dict = {}
    if internal_n > 0:
        internal_results = internal_col.query(
            query_texts=[question],
            n_results=min(internal_n, internal_count),  # cannot request more than count
            include=["documents", "metadatas", "distances"],
        )

    chunks = fuse_scores(market_results, internal_results, effective_alpha, k=k)

    market_chunks = [c for c in chunks if c.source_collection == "market_data"]
    internal_chunks = [c for c in chunks if c.source_collection == "internal_docs"]

    return FusedResult(
        chunks=chunks,
        warnings=warnings,
        alpha_used=effective_alpha,
        market_chunks_count=len(market_chunks),
        internal_chunks_count=len(internal_chunks),
    )
