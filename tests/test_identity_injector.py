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
    assert False, "RED — not implemented"


def test_inject_raises_without_approved():
    assert False, "RED — not implemented"


def test_render_prose_format():
    assert False, "RED — not implemented"
