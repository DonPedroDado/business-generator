"""Wave 0 stubs for REPORT-02 prompt builder assertions — implemented in plan 06-03."""
import pytest


@pytest.mark.skip(reason="Wave 0 stub — implemented in plan 06-03")
def test_prompt_builder_includes_numbered_chunks():
    """Prompt builder includes numbered chunk entries in the assembled prompt (REPORT-02)."""
    pass


@pytest.mark.skip(reason="Wave 0 stub — implemented in plan 06-03")
def test_prompt_builder_market_signal_label():
    """Chunks with source_collection=='market_data' get '[Market Signal]' label in prompt."""
    pass


@pytest.mark.skip(reason="Wave 0 stub — implemented in plan 06-03")
def test_prompt_builder_internal_doc_label():
    """Chunks with source_collection=='internal_docs' get '[Internal Doc]' label in prompt."""
    pass


@pytest.mark.skip(reason="Wave 0 stub — implemented in plan 06-03")
def test_section_parser_returns_five_sections():
    """parse_sections() returns a dict containing all 5 required section name keys."""
    pass


@pytest.mark.skip(reason="Wave 0 stub — implemented in plan 06-03")
def test_source_refs_built_from_cited_indices():
    """build_source_refs() maps 1-based citation indices to chunks[idx-1]."""
    pass
