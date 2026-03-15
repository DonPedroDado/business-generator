"""Wave 0 stubs for REPORT-04 citation verifier assertions — implemented in plan 06-05."""
import pytest


@pytest.mark.skip(reason="Wave 0 stub — implemented in plan 06-05")
def test_citation_verifier_accepts_valid_citations():
    """Citation verifier accepts a narrative with only valid [N] indices (REPORT-04)."""
    pass


@pytest.mark.skip(reason="Wave 0 stub — implemented in plan 06-05")
def test_verifier_retries_on_phantom_citation():
    """A phantom [N] citation in the narrative triggers a retry prompt message."""
    pass


@pytest.mark.skip(reason="Wave 0 stub — implemented in plan 06-05")
def test_verifier_raises_after_max_retries():
    """ReportError is raised after 2 consecutive retry attempts fail."""
    pass
