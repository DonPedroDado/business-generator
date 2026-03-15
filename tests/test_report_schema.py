"""Tests for generate_report() integration — REPORT-01, REPORT-02, REPORT-03."""
from unittest.mock import MagicMock, patch

from business_generator.analyzer import AnalysisResult
from business_generator.retrieval.score_fusion import FusedChunk, FusedResult
from business_generator.report import generate_report


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_fused_chunk(source_collection: str, index: int) -> FusedChunk:
    return FusedChunk(
        text=f"Chunk text from {source_collection} #{index}.",
        fused_score=0.8,
        source_collection=source_collection,
        doc_id=f"{source_collection}::chunk::{index}",
        metadata={"source": f"{source_collection}_source_{index}", "source_url": ""},
    )


def _minimal_config() -> dict:
    return {
        "provider": "openai",
        "api_key": "test-key",
        "model": "gpt-4o",
        "temperature": 0.3,
        "max_tokens": 2000,
        "timeout_seconds": 60,
        "blend_ratio": 0.5,
    }


_MOCK_NARRATIVE = (
    "## Executive Summary\nSummary text [1].\n"
    "## Market Signals\nMarket text [2].\n"
    "## Internal Context\nInternal text.\n"
    "## Contradictions & Tensions\nNone found.\n"
    "## Recommendations\nRecommendation text."
)


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------

def test_generate_report_returns_analysis_result():
    """generate_report() returns an AnalysisResult with non-empty narrative and passthrough warnings."""
    chunk1 = _make_fused_chunk("market_data", 1)
    chunk2 = _make_fused_chunk("internal_docs", 2)
    fused_result = FusedResult(
        chunks=[chunk1, chunk2],
        warnings=["test warning"],
    )

    mock_response = MagicMock()
    mock_response.choices[0].message.content = _MOCK_NARRATIVE

    with patch("business_generator.report.verifier.litellm.completion", return_value=mock_response):
        with patch("business_generator.report.builder.inject_identity", side_effect=lambda msgs: msgs):
            result = generate_report(fused_result, "What are the trends?", _minimal_config())

    assert isinstance(result, AnalysisResult)
    assert result.narrative  # non-empty
    assert result.warnings == ["test warning"]
    assert isinstance(result.sources, list)
    assert isinstance(result.charts_data, list)


def test_warnings_passthrough():
    """AnalysisResult.warnings carries FusedResult.warnings through unchanged."""
    chunk1 = _make_fused_chunk("market_data", 1)
    fused_result = FusedResult(
        chunks=[chunk1],
        warnings=["market collection empty, alpha adjusted to 0.0"],
    )

    mock_response = MagicMock()
    mock_response.choices[0].message.content = (
        "## Executive Summary\nSummary [1].\n"
        "## Market Signals\nx.\n"
        "## Internal Context\ny.\n"
        "## Contradictions & Tensions\nz.\n"
        "## Recommendations\nw."
    )

    with patch("business_generator.report.verifier.litellm.completion", return_value=mock_response):
        with patch("business_generator.report.builder.inject_identity", side_effect=lambda msgs: msgs):
            result = generate_report(fused_result, "Any question?", _minimal_config())

    assert result.warnings == ["market collection empty, alpha adjusted to 0.0"]


def test_generate_report_sources_from_cited_indices():
    """generate_report() builds SourceRef objects for each [N] cited in the narrative."""
    chunk1 = _make_fused_chunk("market_data", 1)
    chunk2 = _make_fused_chunk("internal_docs", 2)
    fused_result = FusedResult(chunks=[chunk1, chunk2], warnings=[])

    # Narrative cites both [1] and [2]
    mock_response = MagicMock()
    mock_response.choices[0].message.content = _MOCK_NARRATIVE

    with patch("business_generator.report.verifier.litellm.completion", return_value=mock_response):
        with patch("business_generator.report.builder.inject_identity", side_effect=lambda msgs: msgs):
            result = generate_report(fused_result, "Trends?", _minimal_config())

    # Narrative cites [1] and [2] — should have 2 source refs
    assert len(result.sources) == 2


def test_generate_report_max_tokens_elevated():
    """generate_report() uses max_tokens >= 4000 for report generation."""
    chunk1 = _make_fused_chunk("market_data", 1)
    fused_result = FusedResult(chunks=[chunk1], warnings=[])

    mock_response = MagicMock()
    mock_response.choices[0].message.content = (
        "## Executive Summary\nSummary [1].\n"
        "## Market Signals\nx.\n"
        "## Internal Context\ny.\n"
        "## Contradictions & Tensions\nz.\n"
        "## Recommendations\nw."
    )

    captured_kwargs = {}

    def capture_completion(**kwargs):
        captured_kwargs.update(kwargs)
        return mock_response

    with patch("business_generator.report.verifier.litellm.completion", side_effect=capture_completion):
        with patch("business_generator.report.builder.inject_identity", side_effect=lambda msgs: msgs):
            generate_report(fused_result, "Trends?", _minimal_config())

    # The config passed to litellm should have max_tokens >= 4000
    assert captured_kwargs.get("max_tokens", 0) >= 4000
