"""Prompt builder for report generation — Phase 6.

Pure functions only. Translates FusedResult.chunks into LLM messages,
parses LLM Markdown output into 5 named sections, and maps cited
indices to SourceRef objects.

Exports:
    SECTION_NAMES             — ordered list of the 5 exact section name strings
    build_report_messages     — assembles numbered-chunk prompt for LLM call
    parse_sections            — splits LLM Markdown output into section dict
    build_source_refs         — maps 1-based cited indices to SourceRef objects
"""
from __future__ import annotations

from business_generator.analyzer import SourceRef
from business_generator.identity.injector import inject_identity
from business_generator.retrieval.score_fusion import FusedChunk

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

SECTION_NAMES = [
    "Executive Summary",
    "Market Signals",
    "Internal Context",
    "Contradictions & Tensions",
    "Recommendations",
]

_COLLECTION_LABELS: dict[str, str] = {
    "market_data": "[Market Signal]",
    "internal_docs": "[Internal Doc]",
}

_SYSTEM_PREAMBLE = (
    "You are a strategic analyst. Answer the question using ONLY the numbered sources below.\n"
    "Cite every claim inline as [N].\n"
    "If market signal data conflicts with internal company documents, explicitly note the "
    "contradiction and cite both sources.\n"
    "\n"
    "Structure your response with exactly these sections:\n"
    "## Executive Summary\n"
    "## Market Signals\n"
    "## Internal Context\n"
    "## Contradictions & Tensions\n"
    "## Recommendations\n"
    "\n"
    "Sources:\n"
)


# ---------------------------------------------------------------------------
# Public functions
# ---------------------------------------------------------------------------


def build_report_messages(chunks: list[FusedChunk], question: str) -> list[dict]:
    """Assemble the LLM messages list for a report generation call.

    Builds a numbered chunk list from *chunks*, prepends the identity pin via
    inject_identity (primacy position), and appends the user question as the
    final message.

    Args:
        chunks:    Ordered list of FusedChunks from score fusion.
        question:  The user's natural-language question.

    Returns:
        List of {"role": ..., "content": ...} dicts ready for LiteLLM.
        Identity pin is always at index 0 (injected by inject_identity).
    """
    numbered_chunks = ""
    for i, chunk in enumerate(chunks, start=1):
        label = _COLLECTION_LABELS.get(chunk.source_collection, "[Unknown]")
        numbered_chunks += f"[{i}] {label} {chunk.text}\n\n"

    system_content = _SYSTEM_PREAMBLE + numbered_chunks

    messages: list[dict] = [
        {"role": "system", "content": system_content},
        {"role": "user", "content": question},
    ]
    # inject_identity prepends the company identity pin at primacy position.
    # Do NOT pass identity= kwarg — let it pull from the approved store.
    return inject_identity(messages)


def parse_sections(narrative: str) -> dict[str, str]:
    """Split LLM Markdown output into the 5 named sections.

    Recognises "## SectionName" headers (exactly as listed in SECTION_NAMES).
    Any text before the first recognised header is discarded.

    Args:
        narrative: Raw Markdown string returned by the LLM.

    Returns:
        Dict mapping each section name in SECTION_NAMES to its text content.
        Missing sections map to an empty string — never raises KeyError.
    """
    sections: dict[str, list[str]] = {name: [] for name in SECTION_NAMES}
    current: str | None = None

    for line in narrative.splitlines():
        if line.startswith("## "):
            header = line[3:].strip()
            if header in sections:
                current = header
                continue  # don't include the header line itself
        if current is not None:
            sections[current].append(line)

    return {k: "\n".join(v).strip() for k, v in sections.items()}


def build_source_refs(cited_indices: set[int], chunks: list[FusedChunk]) -> list[SourceRef]:
    """Map 1-based citation indices to SourceRef objects.

    Args:
        cited_indices: Set of 1-based integers (as written in LLM "[N]" citations).
        chunks:        The same ordered list passed to build_report_messages.

    Returns:
        List of SourceRef objects sorted ascending by index.
        SourceRef.source_label prefers metadata["source_url"], falls back to
        metadata.get("source", chunk.doc_id).
    """
    refs: list[SourceRef] = []
    for idx in sorted(cited_indices):
        chunk = chunks[idx - 1]
        label = (
            chunk.metadata.get("source_url")
            or chunk.metadata.get("source", chunk.doc_id)
        )
        refs.append(SourceRef(
            doc_id=chunk.doc_id,
            excerpt=chunk.text[:200],
            source_label=label,
        ))
    return refs
