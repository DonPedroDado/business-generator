"""Tests for REPORT-02 prompt builder — build_report_messages, parse_sections, build_source_refs."""
import pytest
from unittest.mock import patch

from business_generator.retrieval.score_fusion import FusedChunk


# ---------------------------------------------------------------------------
# Task 1 tests: build_report_messages and parse_sections
# ---------------------------------------------------------------------------


def _make_chunk(text: str, source_collection: str, doc_id: str = "doc1", metadata: dict | None = None) -> FusedChunk:
    """Helper: create a FusedChunk for tests."""
    return FusedChunk(
        text=text,
        fused_score=0.9,
        source_collection=source_collection,
        doc_id=doc_id,
        metadata=metadata or {},
    )


def _identity_passthrough(messages, identity=None):
    """Fake inject_identity — returns messages unchanged, no SQLite required."""
    return messages


def test_prompt_builder_includes_numbered_chunks():
    """Prompt builder includes numbered chunk entries in the assembled prompt (REPORT-02)."""
    from business_generator.report.builder import build_report_messages

    chunks = [
        _make_chunk("First chunk text", "market_data", "doc1"),
        _make_chunk("Second chunk text", "internal_docs", "doc2"),
    ]

    with patch("business_generator.report.builder.inject_identity", side_effect=_identity_passthrough):
        messages = build_report_messages(chunks, "What is the outlook?")

    system_content = next(m["content"] for m in messages if m["role"] == "system")
    assert "[1]" in system_content
    assert "[2]" in system_content
    assert "First chunk text" in system_content
    assert "Second chunk text" in system_content


def test_prompt_builder_market_signal_label():
    """Chunks with source_collection=='market_data' get '[Market Signal]' label in prompt."""
    from business_generator.report.builder import build_report_messages

    chunks = [_make_chunk("Market content", "market_data", "mkt1")]

    with patch("business_generator.report.builder.inject_identity", side_effect=_identity_passthrough):
        messages = build_report_messages(chunks, "question")

    system_content = next(m["content"] for m in messages if m["role"] == "system")
    assert "[Market Signal]" in system_content


def test_prompt_builder_internal_doc_label():
    """Chunks with source_collection=='internal_docs' get '[Internal Doc]' label in prompt."""
    from business_generator.report.builder import build_report_messages

    chunks = [_make_chunk("Internal content", "internal_docs", "int1")]

    with patch("business_generator.report.builder.inject_identity", side_effect=_identity_passthrough):
        messages = build_report_messages(chunks, "question")

    system_content = next(m["content"] for m in messages if m["role"] == "system")
    assert "[Internal Doc]" in system_content


def test_prompt_builder_user_question_is_last():
    """The user question appears as the final message with role='user'."""
    from business_generator.report.builder import build_report_messages

    chunks = [_make_chunk("Some text", "market_data")]

    with patch("business_generator.report.builder.inject_identity", side_effect=_identity_passthrough):
        messages = build_report_messages(chunks, "What is happening?")

    assert messages[-1]["role"] == "user"
    assert messages[-1]["content"] == "What is happening?"


def test_prompt_builder_identity_pin_at_primacy():
    """inject_identity is called — resulting messages list has identity at index 0."""
    from business_generator.report.builder import build_report_messages

    chunks = [_make_chunk("Text", "internal_docs")]
    identity_msg = {"role": "system", "content": "[COMPANY IDENTITY — DO NOT MODIFY]\nAcme Corp."}

    def fake_inject(messages, identity=None):
        return [identity_msg] + messages

    with patch("business_generator.report.builder.inject_identity", side_effect=fake_inject):
        messages = build_report_messages(chunks, "q")

    assert messages[0] == identity_msg


def test_section_parser_returns_five_sections():
    """parse_sections() returns a dict containing all 5 required section name keys."""
    from business_generator.report.builder import parse_sections, SECTION_NAMES

    raw = "## Executive Summary\nx\n## Market Signals\ny"
    result = parse_sections(raw)

    assert set(result.keys()) == set(SECTION_NAMES)
    assert len(SECTION_NAMES) == 5


def test_section_parser_extracts_content():
    """parse_sections() correctly extracts text under each header."""
    from business_generator.report.builder import parse_sections

    raw = (
        "## Executive Summary\nSummary text here.\n"
        "## Market Signals\nMarket details.\n"
        "## Internal Context\nInternal info.\n"
        "## Contradictions & Tensions\nConflicts noted.\n"
        "## Recommendations\nDo this."
    )
    result = parse_sections(raw)

    assert result["Executive Summary"] == "Summary text here."
    assert result["Market Signals"] == "Market details."
    assert result["Internal Context"] == "Internal info."
    assert result["Contradictions & Tensions"] == "Conflicts noted."
    assert result["Recommendations"] == "Do this."


def test_section_parser_missing_section_returns_empty_string():
    """parse_sections with a missing section returns that section as empty string (not KeyError)."""
    from business_generator.report.builder import parse_sections, SECTION_NAMES

    raw = "## Executive Summary\nOnly this section."
    result = parse_sections(raw)

    for name in SECTION_NAMES:
        assert name in result  # no KeyError
    assert result["Market Signals"] == ""
    assert result["Recommendations"] == ""


# ---------------------------------------------------------------------------
# Task 2 tests: build_source_refs
# ---------------------------------------------------------------------------


def test_source_refs_built_from_cited_indices():
    """build_source_refs() maps 1-based citation indices to chunks[idx-1]."""
    from business_generator.report.builder import build_source_refs

    chunks = [
        _make_chunk("First chunk content", "market_data", "doc-001", {"source_url": "https://example.com/1", "source": ""}),
        _make_chunk("Second chunk content", "internal_docs", "doc-002", {"source_url": "", "source": "internal.pdf"}),
        _make_chunk("Third chunk content", "market_data", "doc-003", {"source_url": "https://example.com/3", "source": ""}),
    ]

    refs = build_source_refs({1, 3}, chunks)

    assert len(refs) == 2
    # Sorted by index: 1, 3
    assert refs[0].doc_id == "doc-001"
    assert refs[1].doc_id == "doc-003"
    # Excerpt is first 200 chars
    assert refs[0].excerpt == "First chunk content"
    assert refs[1].excerpt == "Third chunk content"


def test_source_refs_source_url_preferred():
    """SourceRef.source_label uses metadata source_url if non-empty."""
    from business_generator.report.builder import build_source_refs

    chunks = [
        _make_chunk("text", "market_data", "d1", {"source_url": "https://news.example.com", "source": "news"}),
    ]
    refs = build_source_refs({1}, chunks)
    assert refs[0].source_label == "https://news.example.com"


def test_source_refs_source_fallback():
    """SourceRef.source_label falls back to metadata source if source_url is empty."""
    from business_generator.report.builder import build_source_refs

    chunks = [
        _make_chunk("text", "internal_docs", "d1", {"source_url": "", "source": "report.pdf"}),
    ]
    refs = build_source_refs({1}, chunks)
    assert refs[0].source_label == "report.pdf"


def test_source_refs_doc_id_fallback():
    """SourceRef.source_label falls back to doc_id if both source_url and source are missing/empty."""
    from business_generator.report.builder import build_source_refs

    chunks = [
        _make_chunk("text", "internal_docs", "sha256-abc123", {}),
    ]
    refs = build_source_refs({1}, chunks)
    assert refs[0].source_label == "sha256-abc123"


def test_source_refs_excerpt_truncated_to_200():
    """SourceRef.excerpt is truncated to the first 200 characters."""
    from business_generator.report.builder import build_source_refs

    long_text = "A" * 500
    chunks = [
        _make_chunk(long_text, "market_data", "d1", {}),
    ]
    refs = build_source_refs({1}, chunks)
    assert refs[0].excerpt == "A" * 200


def test_source_refs_sorted_ascending():
    """build_source_refs returns SourceRefs sorted by ascending index."""
    from business_generator.report.builder import build_source_refs

    chunks = [
        _make_chunk("one", "market_data", "d1", {}),
        _make_chunk("two", "internal_docs", "d2", {}),
        _make_chunk("three", "market_data", "d3", {}),
    ]
    refs = build_source_refs({3, 1}, chunks)
    assert refs[0].doc_id == "d1"
    assert refs[1].doc_id == "d3"
