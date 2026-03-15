"""Unit tests for business_generator.retrieval — score fusion (Plan 01) and query orchestration (Plan 02).

Plan 01 tests:  test_fuse_scores_formula, test_fuse_scores_sorted,
                test_fuse_scores_trim_to_k, test_fuse_scores_alpha_zero_source,
                test_fuse_scores_alpha_one_source, test_fuse_scores_negative_scores_sort

Plan 02 tests:  test_alpha_zero_returns_only_internal, test_alpha_one_returns_only_market,
                test_alpha_70_proportional_split, test_get_collection_status,
                test_empty_market_fallback, test_both_empty_raises
"""

import uuid
import pytest
import chromadb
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
# Plan 02 tests — query_fused() + get_collection_status() with monkeypatching
# ---------------------------------------------------------------------------


def test_alpha_zero_returns_only_internal(chroma_dual_collections, monkeypatch):
    """Alpha=0.0 with real ChromaDB collections returns only internal chunks."""
    internal_col, market_col = chroma_dual_collections
    import business_generator.retrieval.query as query_mod
    monkeypatch.setattr(query_mod, "get_or_create_internal_docs_collection", lambda: internal_col)
    monkeypatch.setattr(query_mod, "get_or_create_market_data_collection", lambda: market_col)

    result = query_mod.query_fused("company revenue", alpha=0.0, k=10)

    assert all(c.source_collection == "internal_docs" for c in result.chunks), (
        f"Expected all 'internal_docs' but got: {[c.source_collection for c in result.chunks]}"
    )
    assert result.market_chunks_count == 0
    assert len(result.chunks) > 0


def test_alpha_one_returns_only_market(chroma_dual_collections, monkeypatch):
    """Alpha=1.0 with real ChromaDB collections returns only market chunks."""
    internal_col, market_col = chroma_dual_collections
    import business_generator.retrieval.query as query_mod
    monkeypatch.setattr(query_mod, "get_or_create_internal_docs_collection", lambda: internal_col)
    monkeypatch.setattr(query_mod, "get_or_create_market_data_collection", lambda: market_col)

    result = query_mod.query_fused("SaaS growth trends", alpha=1.0, k=10)

    assert all(c.source_collection == "market_data" for c in result.chunks), (
        f"Expected all 'market_data' but got: {[c.source_collection for c in result.chunks]}"
    )
    assert result.internal_chunks_count == 0
    assert len(result.chunks) > 0


def test_alpha_70_proportional_split(chroma_dual_collections, monkeypatch):
    """Alpha=0.7 with 3+3 fixture docs: result length bounded by available chunks; market >= 1."""
    internal_col, market_col = chroma_dual_collections
    import business_generator.retrieval.query as query_mod
    monkeypatch.setattr(query_mod, "get_or_create_internal_docs_collection", lambda: internal_col)
    monkeypatch.setattr(query_mod, "get_or_create_market_data_collection", lambda: market_col)

    result = query_mod.query_fused("market growth", alpha=0.7, k=10)

    # fixture has 3 docs per collection; total available is 6 but k=10; result bounded by docs
    assert len(result.chunks) <= 10
    assert len(result.chunks) > 0
    # with alpha=0.7 we expect market chunks to be present
    assert result.market_chunks_count >= 1, (
        f"Expected at least 1 market chunk but got market_chunks_count={result.market_chunks_count}"
    )
    assert len(result.warnings) == 0


def test_get_collection_status(chroma_dual_collections, monkeypatch):
    """get_collection_status() returns dict with both count keys as ints."""
    internal_col, market_col = chroma_dual_collections
    import business_generator.retrieval.query as query_mod
    monkeypatch.setattr(query_mod, "get_or_create_internal_docs_collection", lambda: internal_col)
    monkeypatch.setattr(query_mod, "get_or_create_market_data_collection", lambda: market_col)

    status = query_mod.get_collection_status()

    assert "internal_docs_count" in status, "Missing 'internal_docs_count' key"
    assert "market_data_count" in status, "Missing 'market_data_count' key"
    assert isinstance(status["internal_docs_count"], int), "internal_docs_count must be int"
    assert isinstance(status["market_data_count"], int), "market_data_count must be int"
    # fixture has 3 docs each
    assert status["internal_docs_count"] == 3
    assert status["market_data_count"] == 3


def test_empty_market_fallback(internal_docs, market_data, monkeypatch):
    """When market collection is empty, query_fused adjusts alpha to 0.0 with warning."""
    import business_generator.retrieval.query as query_mod
    # Populate internal_docs with 3 chunks; market_data fixture is empty
    internal_docs.add(
        ids=["int::chunk::0", "int::chunk::1", "int::chunk::2"],
        documents=[
            "Acme Corp annual revenue grew 15% in 2025.",
            "Product Suite market penetration reached 30% in SMB segment.",
            "Strategic priority: expand into APAC region by Q3 2026.",
        ],
        metadatas=[
            {"source_url": "annual_report.pdf"},
            {"source_url": "product_brief.docx"},
            {"source_url": "strategy_deck.pdf"},
        ],
    )
    monkeypatch.setattr(query_mod, "get_or_create_internal_docs_collection", lambda: internal_docs)
    monkeypatch.setattr(query_mod, "get_or_create_market_data_collection", lambda: market_data)

    result = query_mod.query_fused("company revenue", alpha=0.7, k=10)

    assert len(result.warnings) > 0, "Expected warning for empty market_data collection"
    assert any("market_data collection is empty" in w for w in result.warnings), (
        f"Expected 'market_data collection is empty' in warnings but got: {result.warnings}"
    )
    assert result.alpha_used == 0.0, f"Expected alpha_used=0.0 but got {result.alpha_used}"
    assert all(c.source_collection == "internal_docs" for c in result.chunks), (
        f"Expected all internal_docs chunks but got: {[c.source_collection for c in result.chunks]}"
    )


def test_both_empty_raises(internal_docs, market_data, monkeypatch):
    """When both collections are empty, query_fused raises RetrievalError."""
    import business_generator.retrieval.query as query_mod
    # Both fixtures are empty — no documents added
    monkeypatch.setattr(query_mod, "get_or_create_internal_docs_collection", lambda: internal_docs)
    monkeypatch.setattr(query_mod, "get_or_create_market_data_collection", lambda: market_data)

    with pytest.raises(RetrievalError):
        query_mod.query_fused("anything", alpha=0.5, k=10)


# ---------------------------------------------------------------------------
# Phase 5: Integration tests — real ChromaDB, no mocks (except collection injection)
# ---------------------------------------------------------------------------

@pytest.mark.integration
def test_integration_alpha_zero_exclusive_internal(chroma_dual_collections, monkeypatch):
    """alpha=0.0 → all returned chunks from internal_docs; market_data not queried."""
    internal_col, market_col = chroma_dual_collections
    import business_generator.retrieval.query as query_mod
    monkeypatch.setattr(query_mod, "get_or_create_internal_docs_collection", lambda: internal_col)
    monkeypatch.setattr(query_mod, "get_or_create_market_data_collection", lambda: market_col)

    result = query_mod.query_fused("company strategy", alpha=0.0, k=10)

    assert isinstance(result, FusedResult)
    assert len(result.chunks) > 0
    assert all(c.source_collection == "internal_docs" for c in result.chunks), (
        f"Expected all internal_docs but got: {[c.source_collection for c in result.chunks]}"
    )
    assert result.market_chunks_count == 0
    assert result.alpha_used == 0.0
    assert result.warnings == []  # no fallback triggered — alpha was already 0.0


@pytest.mark.integration
def test_integration_alpha_one_exclusive_market(chroma_dual_collections, monkeypatch):
    """alpha=1.0 → all returned chunks from market_data; internal_docs not queried."""
    internal_col, market_col = chroma_dual_collections
    import business_generator.retrieval.query as query_mod
    monkeypatch.setattr(query_mod, "get_or_create_internal_docs_collection", lambda: internal_col)
    monkeypatch.setattr(query_mod, "get_or_create_market_data_collection", lambda: market_col)

    result = query_mod.query_fused("market growth trends", alpha=1.0, k=10)

    assert isinstance(result, FusedResult)
    assert len(result.chunks) > 0
    assert all(c.source_collection == "market_data" for c in result.chunks), (
        f"Expected all market_data but got: {[c.source_collection for c in result.chunks]}"
    )
    assert result.internal_chunks_count == 0
    assert result.alpha_used == 1.0
    assert result.warnings == []


@pytest.mark.integration
def test_integration_alpha_70_proportional_distribution(chroma_dual_collections, monkeypatch):
    """alpha=0.7 → chunk distribution reflects alpha; len(chunks) <= k; no warnings."""
    internal_col, market_col = chroma_dual_collections
    import business_generator.retrieval.query as query_mod
    monkeypatch.setattr(query_mod, "get_or_create_internal_docs_collection", lambda: internal_col)
    monkeypatch.setattr(query_mod, "get_or_create_market_data_collection", lambda: market_col)

    result = query_mod.query_fused("business revenue growth", alpha=0.7, k=10)

    assert isinstance(result, FusedResult)
    assert len(result.chunks) <= 10, f"Expected <= 10 chunks but got {len(result.chunks)}"
    # Both collections contribute (fixture has 3 chunks each; alpha=0.7 requests ceil(7) market + ceil(3) internal)
    # With only 3 per collection, actual counts are bounded by available chunks
    assert result.market_chunks_count >= 1, "Expected at least 1 market chunk at alpha=0.7"
    assert result.internal_chunks_count >= 1, "Expected at least 1 internal chunk at alpha=0.7"
    assert result.warnings == []
    # Verify sorted order
    scores = [c.fused_score for c in result.chunks]
    assert scores == sorted(scores, reverse=True), "Chunks must be sorted descending by fused_score"
    # Print source distribution for human-verify checkpoint
    print(f"\n  alpha=0.7 result: market={result.market_chunks_count}, internal={result.internal_chunks_count}, total={len(result.chunks)}")
    for chunk in result.chunks:
        print(f"    [{chunk.source_collection}] score={chunk.fused_score:.4f} | {chunk.text[:60]}...")
