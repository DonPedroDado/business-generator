"""Tests for IDENTITY-01 — generate_identity() function.

RED phase: all test bodies raise AssertionError until Task 2 implements
src/business_generator/identity/generator.py.
"""
import pytest

# This import will fail until Task 2 — that is expected in the RED phase.
from business_generator.identity.generator import generate_identity  # noqa: F401
from business_generator.identity.pipeline import IdentityStatus

VALID_IDENTITY_DICT = {
    "company_name": "Acme Corp",
    "industry": "Enterprise SaaS",
    "core_products": ["Project Suite"],
    "differentiators": ["AI-first"],
    "strategic_priorities": ["SMB growth"],
    "additional_context": None,
}


def test_generate_success():
    """generate_identity() returns IdentityResult with SUCCESS and populated CompanyIdentity."""
    assert False, "RED — not implemented"


def test_generate_llm_failure():
    """generate_identity() returns IdentityResult with LLM_ERROR when litellm.completion raises."""
    assert False, "RED — not implemented"


def test_generate_no_documents():
    """generate_identity() returns IdentityResult with NO_DOCUMENTS on empty collection."""
    assert False, "RED — not implemented"


def test_generate_invalid_json():
    """generate_identity() returns IdentityResult with VALIDATION_ERROR on malformed LLM JSON."""
    assert False, "RED — not implemented"
