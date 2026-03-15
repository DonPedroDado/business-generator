"""Provider integration tests — one per provider (OpenAI, Anthropic, Mistral, Ollama).

Each test proves the full config-load -> LiteLLM call -> JSON parse -> Pydantic validation
chain end-to-end.  All four tests skip cleanly when their corresponding env vars are absent
(the default CI behavior).

Acceptance criteria (CONFIG-01 through CONFIG-04):
  - Running this file with no API keys set produces 4 skips, 0 failures.
  - Each test, when run with a real key, returns IdentityResult(status=SUCCESS) with a
    populated CompanyIdentity.
"""
import os

import httpx
import pytest

from business_generator.config_loader import ConfigError  # noqa: F401 — imported for assertions
from business_generator.identity.generator import generate_identity
from business_generator.identity.pipeline import IdentityStatus


# ---------------------------------------------------------------------------
# OpenAI
# ---------------------------------------------------------------------------


@pytest.mark.integration
@pytest.mark.skipif(not os.getenv("OPENAI_API_KEY"), reason="OPENAI_API_KEY not set")
def test_openai_identity_round_trip(populated_chroma):
    """Full round-trip: load config -> call OpenAI gpt-4o-mini -> validate CompanyIdentity."""
    config = {
        "provider": "openai",
        "model": "gpt-4o-mini",
        "api_key": os.environ["OPENAI_API_KEY"],
    }
    result = generate_identity(config=config, collection=populated_chroma)
    assert result.status == IdentityStatus.SUCCESS
    assert result.identity is not None
    assert result.identity.company_name


# ---------------------------------------------------------------------------
# Anthropic
# ---------------------------------------------------------------------------


@pytest.mark.integration
@pytest.mark.skipif(not os.getenv("ANTHROPIC_API_KEY"), reason="ANTHROPIC_API_KEY not set")
def test_anthropic_identity_round_trip(populated_chroma):
    """Full round-trip: load config -> call Anthropic claude-3-haiku -> validate CompanyIdentity."""
    config = {
        "provider": "anthropic",
        "model": "claude-3-haiku-20240307",
        "api_key": os.environ["ANTHROPIC_API_KEY"],
    }
    result = generate_identity(config=config, collection=populated_chroma)
    assert result.status == IdentityStatus.SUCCESS
    assert result.identity is not None
    assert result.identity.company_name


# ---------------------------------------------------------------------------
# Mistral
# ---------------------------------------------------------------------------


@pytest.mark.integration
@pytest.mark.skipif(not os.getenv("MISTRAL_API_KEY"), reason="MISTRAL_API_KEY not set")
def test_mistral_identity_round_trip(populated_chroma):
    """Full round-trip: load config -> call Mistral mistral-small-latest -> validate CompanyIdentity."""
    config = {
        "provider": "mistral",
        "model": "mistral-small-latest",
        "api_key": os.environ["MISTRAL_API_KEY"],
    }
    result = generate_identity(config=config, collection=populated_chroma)
    assert result.status == IdentityStatus.SUCCESS
    assert result.identity is not None
    assert result.identity.company_name


# ---------------------------------------------------------------------------
# Ollama (local — imperative skip, not skipif decorator)
# ---------------------------------------------------------------------------


@pytest.mark.integration
def test_ollama_identity_round_trip(populated_chroma):
    """Full round-trip: load config -> call Ollama llama3.2 -> validate CompanyIdentity.

    Skips if:
      - OLLAMA_ENABLED env var is not set, OR
      - Ollama is not running at localhost:11434

    The skip is imperative (inside the test body) rather than a skipif decorator
    so that pytest does NOT probe the network at collection time.
    """
    if not os.getenv("OLLAMA_ENABLED"):
        pytest.skip("OLLAMA_ENABLED not set — skipping Ollama integration test")
    try:
        httpx.get("http://localhost:11434/api/tags", timeout=2.0)
    except Exception:
        pytest.skip("Ollama not running at localhost:11434")

    config = {
        "provider": "ollama",
        "model": "llama3.2",
        "api_key": "ollama",
        "base_url": "http://localhost:11434",
    }
    result = generate_identity(config=config, collection=populated_chroma)
    assert result.status == IdentityStatus.SUCCESS
    assert result.identity is not None
    assert result.identity.company_name
