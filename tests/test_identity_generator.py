"""Tests for IDENTITY-01 — generate_identity() function.

Covers all four required behaviors:
  - SUCCESS: LLM returns valid JSON → populated CompanyIdentity
  - LLM_ERROR: litellm.completion raises → no partial writes
  - NO_DOCUMENTS: collection is empty → clear error message
  - VALIDATION_ERROR: LLM returns malformed JSON → typed error result
"""
import json
from unittest.mock import MagicMock, patch

import pytest

from business_generator.identity.generator import generate_identity
from business_generator.identity.pipeline import IdentityStatus


def mock_llm_response(identity_dict: dict) -> MagicMock:
    """Return a MagicMock that mimics a litellm completion response."""
    mock = MagicMock()
    mock.choices[0].message.content = json.dumps(identity_dict)
    return mock

VALID_IDENTITY_DICT = {
    "company_name": "Acme Corp",
    "industry": "Enterprise SaaS",
    "core_products": ["Project Suite"],
    "differentiators": ["AI-first"],
    "strategic_priorities": ["SMB growth"],
    "additional_context": None,
}

_TEST_CONFIG = {"provider": "openai", "model": "gpt-4o", "api_key": "sk-test"}


def test_generate_success(populated_chroma):
    """generate_identity() returns SUCCESS with populated CompanyIdentity on valid LLM JSON."""
    with patch("litellm.completion", return_value=mock_llm_response(VALID_IDENTITY_DICT)):
        result = generate_identity(config=_TEST_CONFIG, collection=populated_chroma)

    assert result.status == IdentityStatus.SUCCESS
    assert result.identity is not None
    assert result.identity.company_name == "Acme Corp"
    assert result.identity.industry == "Enterprise SaaS"
    assert result.identity.core_products == ["Project Suite"]
    assert result.error is None


def test_generate_llm_failure(populated_chroma):
    """generate_identity() returns LLM_ERROR when litellm.completion raises."""
    with patch("litellm.completion", side_effect=Exception("API error")):
        result = generate_identity(config=_TEST_CONFIG, collection=populated_chroma)

    assert result.status == IdentityStatus.LLM_ERROR
    assert result.identity is None
    assert result.error is not None
    assert "API error" in result.error


def test_generate_no_documents(tmp_chroma_client):
    """generate_identity() returns NO_DOCUMENTS when the collection is empty."""
    import uuid
    empty_collection = tmp_chroma_client.get_or_create_collection(
        name=f"empty_{uuid.uuid4().hex}",
        metadata={"hnsw:space": "cosine"},
    )
    result = generate_identity(config=_TEST_CONFIG, collection=empty_collection)

    assert result.status == IdentityStatus.NO_DOCUMENTS
    assert result.error is not None
    assert "No documents" in result.error


def test_generate_invalid_json(populated_chroma):
    """generate_identity() returns VALIDATION_ERROR when LLM returns malformed JSON."""
    bad_mock = mock_llm_response({})
    bad_mock.choices[0].message.content = "not-json"

    with patch("litellm.completion", return_value=bad_mock):
        result = generate_identity(config=_TEST_CONFIG, collection=populated_chroma)

    assert result.status == IdentityStatus.VALIDATION_ERROR
    assert result.identity is None
    assert result.error is not None
