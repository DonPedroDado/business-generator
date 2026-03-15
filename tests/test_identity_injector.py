"""Tests for business_generator.identity.injector — IDENTITY-03.

3 unit tests covering:
  - inject_identity() prepends a system message at primacy position
  - inject_identity() raises RuntimeError when no approved identity exists
  - render_prose() returns a natural-language paragraph (no YAML/JSON braces)
"""
import pytest
from unittest.mock import patch

from business_generator.identity.injector import inject_identity, render_prose
from business_generator.identity.models import CompanyIdentity

# ---------------------------------------------------------------------------
# Shared fixture
# ---------------------------------------------------------------------------

SAMPLE_IDENTITY = CompanyIdentity(
    company_name="Acme Corp",
    industry="SaaS",
    core_products=["Project Suite", "Analytics Hub"],
    differentiators=["AI-first tooling", "SMB focus"],
    strategic_priorities=["Expand SMB market", "Launch AI features"],
    additional_context=None,
)


# ---------------------------------------------------------------------------
# Test stubs — RED phase
# ---------------------------------------------------------------------------


def test_inject_prepends_system_message():
    """inject_identity with a known identity prepends a system message at index 0."""
    user_msg = {"role": "user", "content": "hello"}
    result = inject_identity([user_msg], identity=SAMPLE_IDENTITY)

    assert len(result) == 2
    assert result[0]["role"] == "system"
    assert result[0]["content"].startswith("[COMPANY IDENTITY")
    assert result[1]["role"] == "user"


def test_inject_raises_without_approved():
    """inject_identity raises RuntimeError when store has no approved identity."""
    with patch("business_generator.identity.store.get_active", return_value=None):
        with pytest.raises(RuntimeError) as exc_info:
            inject_identity([{"role": "user", "content": "hello"}])
    assert "No approved" in str(exc_info.value)


def test_render_prose_format():
    """render_prose returns a prose string with no JSON/YAML braces and key fields."""
    result = render_prose(SAMPLE_IDENTITY)

    assert isinstance(result, str)
    assert "{" not in result
    assert SAMPLE_IDENTITY.company_name in result
    assert SAMPLE_IDENTITY.industry in result
    assert SAMPLE_IDENTITY.core_products[0] in result
