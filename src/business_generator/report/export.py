"""Markdown serializer for AnalysisResult — REPORT-01.

Exports:
    to_markdown  — serialize AnalysisResult to a flat Markdown string
"""
from __future__ import annotations

from business_generator.analyzer import AnalysisResult


def to_markdown(result: AnalysisResult) -> str:
    """Serialize an AnalysisResult to a Markdown string.

    The returned string always starts with "# Analysis Report" and includes:
    - The full narrative (which already contains ## section headers from the LLM)
    - A "## Sources" section with numbered entries [1], [2], ...
    - A "## Charts" section (only if result.charts_data is non-empty)
    - A "## Warnings" section (only if result.warnings is non-empty)

    Args:
        result: The AnalysisResult to serialize.

    Returns:
        A Markdown-formatted string.
    """
    lines: list[str] = ["# Analysis Report\n"]

    # Narrative already has ## section headers from parse_sections reconstruction
    lines.append(result.narrative)

    # Sources section — always present (even if empty list)
    lines.append("\n---\n## Sources\n")
    for i, ref in enumerate(result.sources, start=1):
        lines.append(f"[{i}] **{ref.source_label}** — {ref.excerpt[:100]}...")

    # Charts section — only when charts_data is non-empty
    if result.charts_data:
        lines.append("\n---\n## Charts\n")
        for chart in result.charts_data:
            lines.append(f"**{chart.title}** ({chart.chart_type} chart — rendered in dashboard)")

    # Warnings section — only when warnings is non-empty
    if result.warnings:
        lines.append("\n---\n## Warnings\n")
        for w in result.warnings:
            lines.append(f"> {w}")

    return "\n".join(lines)
