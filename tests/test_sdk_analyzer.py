"""Wave 0 stub: Unit tests for Analyzer.analyze() implementation.

Tests covering return type, Jupyter compat, AsyncAnalyzer awaitable, and
full-pipeline deserialization. Written before implementation — these are
RED until Plan 02-04 fill in the analyze() body and add AsyncAnalyzer.

SDK-02: analyze() returns a fully-typed AnalysisResult.
SDK-04: AsyncAnalyzer exposes an awaitable analyze() method.
"""
from __future__ import annotations

import asyncio
from unittest.mock import patch, MagicMock, AsyncMock

import pytest

from business_generator.analyzer import Analyzer, AnalysisResult, SourceRef, ChartSpec


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

_SAMPLE_RESULT = AnalysisResult(
    narrative="Acme Corp is performing well with 15% revenue growth.",
    sources=[
        SourceRef(doc_id="doc1", excerpt="Revenue grew 15%.", source_label="annual_report.pdf"),
    ],
    charts_data=[
        ChartSpec(
            chart_type="bar",
            title="Revenue Growth",
            data={"x": ["2024", "2025"], "y": [100, 115]},
        )
    ],
    warnings=[],
)

_MINIMAL_RESULT = AnalysisResult(
    narrative="Summary here.",
    sources=[],
    charts_data=[],
    warnings=[],
)


def _make_analyzer() -> Analyzer:
    """Return an Analyzer configured for ollama — does not call out to network."""
    return Analyzer(
        provider="ollama",
        api_key="ollama",
        model="llama3.2",
        base_url="http://localhost:11434",
    )


# ---------------------------------------------------------------------------
# Test: analyze() return type
# ---------------------------------------------------------------------------


def test_analyze_returns_typed_result():
    """analyze() returns an AnalysisResult instance when _run_pipeline is mocked.

    FAILS until analyze() is implemented in Plan 02/03.
    """
    az = _make_analyzer()
    with patch.object(az, "_run_pipeline", return_value=_SAMPLE_RESULT):
        result = az.analyze("What are the strategic priorities?")
    assert isinstance(result, AnalysisResult)


def test_analyze_returns_narrative_string():
    """result.narrative is a non-empty string after a mocked analyze() call.

    FAILS until analyze() is implemented.
    """
    az = _make_analyzer()
    with patch.object(az, "_run_pipeline", return_value=_SAMPLE_RESULT):
        result = az.analyze("What are the strategic priorities?")
    assert isinstance(result.narrative, str)
    assert len(result.narrative) > 0


def test_analyze_returns_typed_sources():
    """All items in result.sources are SourceRef instances.

    FAILS until analyze() is implemented.
    """
    az = _make_analyzer()
    with patch.object(az, "_run_pipeline", return_value=_SAMPLE_RESULT):
        result = az.analyze("What are the strategic priorities?")
    for src in result.sources:
        assert isinstance(src, SourceRef)


# ---------------------------------------------------------------------------
# Test: Jupyter compat (running event loop)
# ---------------------------------------------------------------------------


def test_analyze_in_running_loop():
    """analyze() returns AnalysisResult even when an event loop is already running.

    Simulates the Jupyter notebook environment where asyncio.get_event_loop()
    returns an already-running loop. analyze() must use nest_asyncio or an
    equivalent strategy so it does not raise RuntimeError.

    FAILS until Plan 03 adds Jupyter compat via nest_asyncio.
    """
    az = _make_analyzer()

    mock_loop = MagicMock()
    mock_loop.is_running.return_value = True

    with patch("asyncio.get_event_loop", return_value=mock_loop):
        with patch.object(az, "_run_pipeline", return_value=_MINIMAL_RESULT):
            result = az.analyze("Any question")
    assert isinstance(result, AnalysisResult)


# ---------------------------------------------------------------------------
# Test: AsyncAnalyzer awaitable
# ---------------------------------------------------------------------------


@pytest.mark.xfail(strict=False, reason="AsyncAnalyzer not yet implemented — Plan 03")
@pytest.mark.asyncio
async def test_async_analyzer_is_awaitable():
    """AsyncAnalyzer.analyze() is an awaitable coroutine returning AnalysisResult.

    FAILS until Plan 03 adds AsyncAnalyzer to business_generator.analyzer.
    Marked xfail(strict=False) so the file is collectable now.
    """
    try:
        from business_generator.analyzer import AsyncAnalyzer
    except ImportError:
        pytest.skip("AsyncAnalyzer not yet implemented (Plan 03)")

    az = AsyncAnalyzer(
        provider="ollama",
        api_key="ollama",
        model="llama3.2",
        base_url="http://localhost:11434",
    )
    with patch.object(az, "_run_pipeline", new_callable=AsyncMock, return_value=_MINIMAL_RESULT):
        result = await az.analyze("What are the strategic priorities?")
    assert isinstance(result, AnalysisResult)


# ---------------------------------------------------------------------------
# Test: Full pipeline mocked
# ---------------------------------------------------------------------------


def test_full_pipeline_mocked():
    """analyze() returns AnalysisResult after a full mocked pipeline call.

    Verifies end-to-end wiring: Analyzer constructed, analyze() invoked,
    and the result is a properly-typed AnalysisResult.

    FAILS until analyze() is implemented.
    """
    az = _make_analyzer()
    with patch.object(az, "_run_pipeline", return_value=_SAMPLE_RESULT):
        result = az.analyze("Summarize the business strategy.")
    assert isinstance(result, AnalysisResult)
    assert result.narrative
    assert isinstance(result.charts_data, list)
    assert isinstance(result.warnings, list)


# ---------------------------------------------------------------------------
# Test: _deserialize_result reconstructs dataclass
# ---------------------------------------------------------------------------


@pytest.mark.xfail(strict=False, reason="_deserialize_result not yet implemented — Plan 03")
def test_deserialize_result_reconstructs_dataclass():
    """_deserialize_result(dict) returns a fully typed AnalysisResult.

    Converts a raw dict (e.g., from a JSON LLM response) into an
    AnalysisResult with nested SourceRef instances. Verifies that
    the function handles all expected fields correctly.

    FAILS until Plan 03 adds _deserialize_result to business_generator.analyzer.
    Marked xfail(strict=False) so the file is collectable now.
    """
    try:
        from business_generator.analyzer import _deserialize_result
    except ImportError:
        pytest.skip("_deserialize_result not yet implemented (Plan 03)")

    payload = {
        "narrative": "Strategic analysis complete.",
        "sources": [
            {
                "doc_id": "d1",
                "excerpt": "Revenue grew 15%.",
                "source_label": "annual_report.pdf",
            }
        ],
        "charts_data": [],
        "warnings": [],
    }
    result = _deserialize_result(payload)
    assert isinstance(result, AnalysisResult)
    assert isinstance(result.sources[0], SourceRef)
    assert result.sources[0].doc_id == "d1"
    assert result.narrative == "Strategic analysis complete."
