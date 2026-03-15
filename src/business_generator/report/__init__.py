"""Report generation subpackage — Phase 6.

Exports:
    ReportError      — raised when LLM citation grounding fails after max retries
    generate_report  — orchestrates all report submodules into AnalysisResult
"""
from __future__ import annotations

__all__ = ["ReportError", "generate_report"]


class ReportError(Exception):
    """Raised when report generation fails (e.g., phantom citations exhaust retries)."""
    pass


def generate_report(fused_result, question: str, config: dict):
    """Generate an AnalysisResult from a FusedResult.

    Orchestrates the full report pipeline:
      build_report_messages → call_with_citation_retry → parse_sections
      → extract_citation_indices → build_source_refs → extract_charts
      → AnalysisResult

    Args:
        fused_result: FusedResult from score fusion containing chunks and warnings.
        question:     The user's natural-language question.
        config:       LLM config dict from Analyzer._config.

    Returns:
        AnalysisResult with narrative, sources, charts_data, and warnings.

    Raises:
        ReportError: Propagated from call_with_citation_retry after max retries.
    """
    from business_generator.report.builder import (
        build_report_messages,
        parse_sections,
        build_source_refs,
    )
    from business_generator.report.verifier import (
        extract_citation_indices,
        call_with_citation_retry,
    )
    from business_generator.report.charts import extract_charts
    from business_generator.analyzer import AnalysisResult

    chunks = fused_result.chunks

    # Build report-appropriate config: use higher max_tokens for report generation
    report_config = {**config}
    if report_config.get("max_tokens", 2000) < 4000:
        report_config["max_tokens"] = 4000

    # Build messages and call LLM with citation retry
    messages = build_report_messages(chunks, question)
    narrative = call_with_citation_retry(messages, report_config, len(chunks))

    # parse_sections result is available for future section-level access;
    # narrative is passed as-is since it already has the ## headers from the LLM
    _sections = parse_sections(narrative)  # noqa: F841 — available for future callers

    # Build source refs from cited indices
    cited_indices = extract_citation_indices(narrative)
    sources = build_source_refs(cited_indices, chunks)

    # Extract charts from chunk metadata
    charts = extract_charts(chunks)

    return AnalysisResult(
        narrative=narrative,
        sources=sources,
        charts_data=charts,
        warnings=list(fused_result.warnings),
    )
