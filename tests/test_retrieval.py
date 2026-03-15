"""Unit tests for business_generator.retrieval — score fusion (Plan 01).

Plan 01 tests:  test_fuse_scores_formula, test_fuse_scores_sorted,
                test_fuse_scores_trim_to_k, test_fuse_scores_alpha_zero_source,
                test_fuse_scores_alpha_one_source, test_fuse_scores_negative_scores_sort

Plan 02 tests (skipped here):
                test_alpha_zero_returns_only_internal, test_alpha_one_returns_only_market,
                test_alpha_70_proportional_split, test_get_collection_status,
                test_empty_market_fallback, test_both_empty_raises
"""

import pytest
from business_generator.retrieval import fuse_scores, FusedChunk, FusedResult, RetrievalError


# ---------------------------------------------------------------------------
# Helpers — build ChromaDB-style query result dicts without a real DB
# ---------------------------------------------------------------------------

def _make_results(ids, texts, distances, metadatas=None):
    """Build a mock ChromaDB QueryResult dict with the [0]-indexed batch wrapper."""
    if metadatas is None:
        metadatas = [{"source": "test"} for _ in ids]
    return {
        "ids": [list(ids)],
        "documents": [list(texts)],
        "distances": [list(distances)],
        "metadatas": [list(metadatas)],
    }


# ---------------------------------------------------------------------------
# Plan 01 tests — WILL RUN in this plan
# ---------------------------------------------------------------------------


def test_fuse_scores_formula():
    """Market score = alpha * (1 - distance); internal score = (1 - alpha) * (1 - distance)."""
    alpha = 0.7
    market_dist = 0.2   # similarity = 0.8
    internal_dist = 0.3  # similarity = 0.7

    market_results = _make_results(
        ids=["m::chunk::0"],
        texts=["Market chunk text"],
        distances=[market_dist],
        metadatas=[{"source": "news"}],
    )
    internal_results = _make_results(
        ids=["int::chunk::0"],
        texts=["Internal chunk text"],
        distances=[internal_dist],
        metadatas=[{"source_url": "doc.pdf"}],
    )

    chunks = fuse_scores(market_results, internal_results, alpha=alpha, k=10)

    assert len(chunks) == 2

    market_chunk = next(c for c in chunks if c.source_collection == "market_data")
    internal_chunk = next(c for c in chunks if c.source_collection == "internal_docs")

    expected_market_score = alpha * (1.0 - market_dist)
    expected_internal_score = (1.0 - alpha) * (1.0 - internal_dist)

    assert abs(market_chunk.fused_score - expected_market_score) < 1e-9
    assert abs(internal_chunk.fused_score - expected_internal_score) < 1e-9


def test_fuse_scores_sorted():
    """Returned list is sorted descending by fused_score."""
    alpha = 0.5
    # Three market chunks with varying distances (lower distance = higher similarity = higher score)
    market_results = _make_results(
        ids=["m::chunk::0", "m::chunk::1", "m::chunk::2"],
        texts=["High relevance", "Medium relevance", "Low relevance"],
        distances=[0.1, 0.5, 0.9],
        metadatas=[{"source": "news"}, {"source": "news"}, {"source": "news"}],
    )
    internal_results = {}

    chunks = fuse_scores(market_results, internal_results, alpha=alpha, k=10)

    assert len(chunks) == 3
    for i in range(len(chunks) - 1):
        assert chunks[i].fused_score >= chunks[i + 1].fused_score, (
            f"chunk[{i}].fused_score={chunks[i].fused_score} < chunk[{i+1}].fused_score={chunks[i+1].fused_score}"
        )


def test_fuse_scores_trim_to_k():
    """When market_n + internal_n > k, result len == k.

    alpha=0.33, k=10 => ceil(0.33*10)=4 market + ceil(0.67*10)=7 internal = 11 > 10.
    Result must be trimmed to 10.
    """
    alpha = 0.33
    k = 10

    market_results = _make_results(
        ids=[f"m::chunk::{i}" for i in range(4)],
        texts=[f"Market text {i}" for i in range(4)],
        distances=[0.2 + i * 0.05 for i in range(4)],
        metadatas=[{"source": "news"} for _ in range(4)],
    )
    internal_results = _make_results(
        ids=[f"int::chunk::{i}" for i in range(7)],
        texts=[f"Internal text {i}" for i in range(7)],
        distances=[0.3 + i * 0.05 for i in range(7)],
        metadatas=[{"source_url": "doc.pdf"} for _ in range(7)],
    )

    chunks = fuse_scores(market_results, internal_results, alpha=alpha, k=k)

    assert len(chunks) == k, f"Expected {k} chunks but got {len(chunks)}"


def test_fuse_scores_alpha_zero_source():
    """When market_results is empty dict, all returned chunks are source_collection='internal_docs'."""
    alpha = 0.0
    internal_results = _make_results(
        ids=[f"int::chunk::{i}" for i in range(3)],
        texts=[f"Internal text {i}" for i in range(3)],
        distances=[0.2 + i * 0.1 for i in range(3)],
        metadatas=[{"source_url": "doc.pdf"} for _ in range(3)],
    )

    chunks = fuse_scores({}, internal_results, alpha=alpha, k=10)

    assert len(chunks) == 3
    assert all(c.source_collection == "internal_docs" for c in chunks), (
        f"Expected all 'internal_docs' but got: {[c.source_collection for c in chunks]}"
    )


def test_fuse_scores_alpha_one_source():
    """When internal_results is empty dict, all returned chunks are source_collection='market_data'."""
    alpha = 1.0
    market_results = _make_results(
        ids=[f"m::chunk::{i}" for i in range(3)],
        texts=[f"Market text {i}" for i in range(3)],
        distances=[0.2 + i * 0.1 for i in range(3)],
        metadatas=[{"source": "news"} for _ in range(3)],
    )

    chunks = fuse_scores(market_results, {}, alpha=alpha, k=10)

    assert len(chunks) == 3
    assert all(c.source_collection == "market_data" for c in chunks), (
        f"Expected all 'market_data' but got: {[c.source_collection for c in chunks]}"
    )


def test_fuse_scores_negative_scores_sort():
    """Negative fused_scores (distance > 1.0) are NOT clamped and sort correctly."""
    alpha = 0.5
    # distance=1.5 => similarity=-0.5 => fused_score = 0.5 * (-0.5) = -0.25
    market_results = _make_results(
        ids=["m::chunk::anti"],
        texts=["Anti-correlated chunk"],
        distances=[1.5],
        metadatas=[{"source": "news"}],
    )
    # distance=0.2 => similarity=0.8 => fused_score = 0.5 * 0.8 = 0.4  (positive, higher)
    internal_results = _make_results(
        ids=["int::chunk::pos"],
        texts=["Positive chunk"],
        distances=[0.2],
        metadatas=[{"source_url": "doc.pdf"}],
    )

    chunks = fuse_scores(market_results, internal_results, alpha=alpha, k=10)

    assert len(chunks) == 2
    # Positive score chunk must be first
    assert chunks[0].fused_score > 0, "First chunk should have positive score"
    assert chunks[1].fused_score < 0, "Second chunk should have negative score (not clamped)"
    # Confirm sort is correct
    assert chunks[0].fused_score >= chunks[1].fused_score


# ---------------------------------------------------------------------------
# Plan 02 tests — SKIPPED in this plan
# ---------------------------------------------------------------------------


@pytest.mark.skip(reason="plan 02")
def test_alpha_zero_returns_only_internal():
    """Alpha=0.0 with real ChromaDB collections returns only internal chunks (plan 02)."""
    pass


@pytest.mark.skip(reason="plan 02")
def test_alpha_one_returns_only_market():
    """Alpha=1.0 with real ChromaDB collections returns only market chunks (plan 02)."""
    pass


@pytest.mark.skip(reason="plan 02")
def test_alpha_70_proportional_split():
    """Alpha=0.7 with real ChromaDB collections yields approximately 70/30 split (plan 02)."""
    pass


@pytest.mark.skip(reason="plan 02")
def test_get_collection_status():
    """get_collection_status() returns correct doc and chunk counts (plan 02)."""
    pass


@pytest.mark.skip(reason="plan 02")
def test_empty_market_fallback():
    """When market collection is empty, query_fused falls back gracefully (plan 02)."""
    pass


@pytest.mark.skip(reason="plan 02")
def test_both_empty_raises():
    """When both collections are empty, query_fused raises RetrievalError (plan 02)."""
    pass
