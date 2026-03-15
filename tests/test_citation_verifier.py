"""Tests for citation verifier — REPORT-04."""
import pytest
from unittest.mock import MagicMock, patch

from business_generator.report.verifier import (
    extract_citation_indices,
    verify_citations,
    call_with_citation_retry,
)
from business_generator.report import ReportError


def _make_litellm_response(content: str) -> MagicMock:
    """Build a MagicMock that looks like a litellm.completion response."""
    response = MagicMock()
    response.choices[0].message.content = content
    return response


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
# call_with_citation_retry
# ---------------------------------------------------------------------------

_CONFIG = {"provider": "openai", "model": "gpt-4o", "api_key": "test-key"}
_PATCH = "business_generator.report.verifier.litellm.completion"


def test_call_with_citation_retry_returns_on_first_valid():
    """When LLM returns valid citations on first attempt, returns the narrative immediately."""
    messages = [{"role": "user", "content": "Analyse [1]."}]
    with patch(_PATCH, return_value=_make_litellm_response("Valid [1] narrative.")) as mock_llm:
        result = call_with_citation_retry(messages, _CONFIG, chunk_count=2)

    assert result == "Valid [1] narrative."
    assert mock_llm.call_count == 1


def test_verifier_retries_on_phantom_citation():
    """A phantom [99] triggers a retry; second call with valid narrative is returned."""
    side_effects = [
        _make_litellm_response("Bad [99] narrative."),   # attempt 0 — phantom
        _make_litellm_response("Good [1] narrative."),   # attempt 1 — valid
    ]
    messages = [{"role": "user", "content": "Analyse."}]

    with patch(_PATCH, side_effect=side_effects) as mock_llm:
        result = call_with_citation_retry(messages, _CONFIG, chunk_count=2)

    assert result == "Good [1] narrative."
    assert mock_llm.call_count == 2

    # Second call should have corrective instruction appended
    second_call_messages = mock_llm.call_args_list[1][1]["messages"]
    assert any("Revise to cite only valid sources" in m.get("content", "") for m in second_call_messages)


def test_verifier_raises_after_max_retries():
    """ReportError is raised after exactly 2 retries (3 total LLM calls)."""
    messages = [{"role": "user", "content": "Analyse."}]

    with patch(_PATCH, return_value=_make_litellm_response("Always bad [99].")):
        with pytest.raises(ReportError):
            call_with_citation_retry(messages, _CONFIG, chunk_count=2, max_retries=2)


def test_call_with_citation_retry_call_count_on_max_retries():
    """Exactly max_retries+1 LLM calls made before ReportError."""
    messages = [{"role": "user", "content": "Analyse."}]

    with patch(_PATCH, return_value=_make_litellm_response("Always bad [99].")) as mock_llm:
        with pytest.raises(ReportError):
            call_with_citation_retry(messages, _CONFIG, chunk_count=2, max_retries=2)

    assert mock_llm.call_count == 3  # attempt 0, 1, 2


def test_call_with_citation_retry_does_not_mutate_original_messages():
    """Original messages list is not mutated during retries."""
    original = [{"role": "user", "content": "Analyse."}]
    original_copy = list(original)

    with patch(_PATCH, return_value=_make_litellm_response("Always bad [99].")):
        with pytest.raises(ReportError):
            call_with_citation_retry(original, _CONFIG, chunk_count=2, max_retries=2)

    # Original list must be unchanged
    assert original == original_copy
    assert len(original) == 1
