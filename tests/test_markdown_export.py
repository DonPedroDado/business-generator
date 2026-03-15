"""Tests for to_markdown() Markdown serializer — REPORT-01."""
from business_generator.analyzer import AnalysisResult, SourceRef, ChartSpec
from business_generator.report.export import to_markdown


def test_markdown_export_structure():
    """to_markdown() returns a string containing '# Analysis Report', section headers, and a source list."""
    source = SourceRef(doc_id="doc1", excerpt="Some excerpt about the market.", source_label="https://example.com")
    result = AnalysisResult(
        narrative="## Executive Summary\nThis is the summary.",
        sources=[source],
    )
    output = to_markdown(result)
    assert "# Analysis Report" in output
    assert "## Sources" in output
    assert "Executive Summary" in output
    assert "[1]" in output


def test_markdown_export_warnings_section():
    """to_markdown() includes a Warnings section when result.warnings is non-empty."""
    result = AnalysisResult(
        narrative="## Executive Summary\ntext.",
        sources=[],
        warnings=["collection empty"],
    )
    output = to_markdown(result)
    assert "> collection empty" in output
    assert "## Warnings" in output


def test_markdown_export_no_warnings_when_empty():
    """to_markdown() does NOT include a Warnings section when result.warnings is empty."""
    result = AnalysisResult(
        narrative="## Executive Summary\ntext.",
        sources=[],
        warnings=[],
    )
    output = to_markdown(result)
    assert "## Warnings" not in output


def test_markdown_export_no_sources_no_crash():
    """to_markdown() with 0 sources returns a valid string without crashing."""
    result = AnalysisResult(
        narrative="## Executive Summary\ntext.",
        sources=[],
    )
    output = to_markdown(result)
    assert isinstance(output, str)
    assert "# Analysis Report" in output
    assert "## Sources" in output


def test_markdown_export_charts_section_omitted_when_empty():
    """to_markdown() does NOT include a Charts section when charts_data is empty."""
    result = AnalysisResult(
        narrative="## Executive Summary\ntext.",
        sources=[],
        charts_data=[],
    )
    output = to_markdown(result)
    assert "## Charts" not in output


def test_markdown_export_charts_section_present_when_populated():
    """to_markdown() includes a Charts section when charts_data is non-empty."""
    chart = ChartSpec(chart_type="line", title="Stock Price", data={"x": [1, 2], "y": [10, 20]})
    result = AnalysisResult(
        narrative="## Executive Summary\ntext.",
        sources=[],
        charts_data=[chart],
    )
    output = to_markdown(result)
    assert "## Charts" in output
    assert "Stock Price" in output
