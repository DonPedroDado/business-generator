"""Tests for citation verifier — REPORT-04."""
import pytest

from business_generator.report.verifier import (
    extract_citation_indices,
    verify_citations,
)


# ---------------------------------------------------------------------------
# extract_citation_indices
# ---------------------------------------------------------------------------

def test_extract_citation_indices_returns_set():
    """extract_citation_indices("text [1] and [3]") returns {1, 3}."""
    assert extract_citation_indices("text [1] and [3]") == {1, 3}


def test_extract_citation_indices_empty_text():
    """extract_citation_indices with no citations returns empty set."""
    assert extract_citation_indices("no citations here") == set()


def test_extract_citation_indices_deduplicates():
    """extract_citation_indices deduplicates repeated indices."""
    assert extract_citation_indices("[10] [10]") == {10}


def test_extract_citation_indices_empty_string():
    """extract_citation_indices('') returns set()."""
    assert extract_citation_indices("") == set()


# ---------------------------------------------------------------------------
# verify_citations — acceptance tests
# ---------------------------------------------------------------------------

def test_citation_verifier_accepts_valid_citations():
    """All indices in range 1..chunk_count — returns []."""
    assert verify_citations("[1] and [2]", chunk_count=3) == []


def test_citation_verifier_phantom_above_range():
    """Index above chunk_count is a phantom — returned in result."""
    assert verify_citations("[1] and [5]", chunk_count=3) == [5]


def test_citation_verifier_phantom_zero():
    """Index [0] is a phantom — valid range is 1..N."""
    assert verify_citations("[0] ok", chunk_count=3) == [0]


def test_citation_verifier_empty_narrative():
    """Empty narrative (no citations) returns [] — not a phantom."""
    assert verify_citations("", chunk_count=3) == []


def test_citation_verifier_all_in_range():
    """All citations exactly at boundaries are valid."""
    assert verify_citations("[1] and [3]", chunk_count=3) == []


def test_citation_verifier_all_phantoms():
    """Multiple phantoms all returned."""
    result = verify_citations("[0] and [5]", chunk_count=3)
    assert sorted(result) == [0, 5]


# ---------------------------------------------------------------------------
# Task 2 stubs — implemented once call_with_citation_retry exists
# ---------------------------------------------------------------------------

@pytest.mark.skip(reason="Wave 0 stub — implemented in plan 06-03 Task 2")
def test_verifier_retries_on_phantom_citation():
    """A phantom [N] citation in the narrative triggers a retry prompt message."""
    pass


@pytest.mark.skip(reason="Wave 0 stub — implemented in plan 06-03 Task 2")
def test_verifier_raises_after_max_retries():
    """ReportError is raised after 2 consecutive retry attempts fail."""
    pass
