"""Contract tests for Analyzer SDK stub — Phase 3 Plan 03.

These tests lock the public API before Phase 8 implements it.
All tests must pass GREEN once src/business_generator/analyzer.py exists.
"""
import pytest

from business_generator.analyzer import (
    AnalysisResult,
    Analyzer,
    ChartSpec,
    SourceRef,
)
from business_generator.config_loader import ConfigError


# ---------------------------------------------------------------------------
# Dataclass shape tests
# ---------------------------------------------------------------------------


def test_analysis_result_fields():
    """AnalysisResult has narrative (str), sources (list), charts_data (list), warnings (list)."""
    result = AnalysisResult(narrative="summary text")
    assert result.narrative == "summary text"
    assert isinstance(result.sources, list)
    assert isinstance(result.charts_data, list)
    assert isinstance(result.warnings, list)


def test_source_ref_fields():
    """SourceRef has doc_id (str), excerpt (str), source_label (str)."""
    ref = SourceRef(doc_id="doc-1", excerpt="some text", source_label="report.pdf")
    assert ref.doc_id == "doc-1"
    assert ref.excerpt == "some text"
    assert ref.source_label == "report.pdf"


def test_chart_spec_fields():
    """ChartSpec has chart_type (str), title (str), data (dict)."""
    spec = ChartSpec(chart_type="bar", title="Revenue", data={"x": [1, 2], "y": [3, 4]})
    assert spec.chart_type == "bar"
    assert spec.title == "Revenue"
    assert isinstance(spec.data, dict)


# ---------------------------------------------------------------------------
# Analyzer construction tests
# ---------------------------------------------------------------------------


def test_analyzer_valid_init():
    """Analyzer(provider='openai', api_key='sk-test', model='gpt-4o') constructs without error."""
    analyzer = Analyzer(provider="openai", api_key="sk-test", model="gpt-4o")
    assert analyzer is not None


def test_analyzer_empty_api_key_raises_config_error():
    """Analyzer(provider='openai', api_key='', model='gpt-4o') raises ConfigError at __init__."""
    with pytest.raises(ConfigError):
        Analyzer(provider="openai", api_key="", model="gpt-4o")


def test_analyzer_default_values():
    """Analyzer default parameter values match locked decisions."""
    analyzer = Analyzer(provider="openai", api_key="sk-test", model="gpt-4o")
    assert analyzer._config["temperature"] == 0.3
    assert analyzer._config["max_tokens"] == 2000
    assert analyzer._config["timeout_seconds"] == 60
    assert analyzer._config["blend_ratio"] == 0.5


# ---------------------------------------------------------------------------
# Analyzer.analyze() stub test
# ---------------------------------------------------------------------------


@pytest.mark.xfail(
    strict=True,
    reason=(
        "Phase 8 Plan 03 replaced the NotImplementedError stub with a real implementation. "
        "This test is now permanently expected to fail — it verifies the OLD stub contract."
    ),
)
def test_analyze_raises_not_implemented():
    """analyzer.analyze('question') raises NotImplementedError (stub body).

    XFAIL(strict=True): Phase 8 implementation replaced the stub. This test is
    retained as a tombstone to document the contract change — it is expected to
    fail now that analyze() delegates to _run_pipeline() instead of raising.
    """
    analyzer = Analyzer(provider="openai", api_key="sk-test", model="gpt-4o")
    with pytest.raises(NotImplementedError):
        analyzer.analyze("What are the market trends for this company?")


# ---------------------------------------------------------------------------
# Dataclass importability (belt-and-suspenders)
# ---------------------------------------------------------------------------


def test_dataclasses_are_importable():
    """AnalysisResult, SourceRef, ChartSpec are importable from business_generator.analyzer."""
    # All four names are imported at the top of this module — reaching here proves it.
    assert AnalysisResult is not None
    assert SourceRef is not None
    assert ChartSpec is not None
    assert Analyzer is not None
