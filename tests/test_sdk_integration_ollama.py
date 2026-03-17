"""Wave 0 stub: Ollama end-to-end integration test for the Analyzer SDK.

Addresses the STATE.md blocker:
  "Ollama end-to-end flow (local embedding + local LLM) has not been validated
   in this specific stack combination."

This test follows the imperative skip pattern from test_integration_providers.py:
skip inside the test body (NOT a skipif decorator) so pytest does NOT probe
localhost:11434 at collection time.

Run with Ollama active:
    OLLAMA_ENABLED=1 python -m pytest tests/test_sdk_integration_ollama.py -v
"""
from __future__ import annotations

import os

import httpx
import pytest

from business_generator import Analyzer
from business_generator.analyzer import AnalysisResult


@pytest.mark.integration
def test_ollama_full_pipeline_end_to_end():
    """Full analyze() with Ollama — ingest -> fetch -> blend -> report.

    Addresses STATE.md blocker: Ollama end-to-end flow unvalidated.

    Skips cleanly when:
    - OLLAMA_ENABLED env var is not set (CI default)
    - Ollama is not running at localhost:11434
    """
    if not os.getenv("OLLAMA_ENABLED"):
        pytest.skip("OLLAMA_ENABLED not set")
    try:
        httpx.get("http://localhost:11434/api/tags", timeout=2.0)
    except Exception:
        pytest.skip("Ollama not running at localhost:11434")

    az = Analyzer(
        provider="ollama",
        api_key="ollama",
        model="llama3.2",
        base_url="http://localhost:11434",
    )
    result = az.analyze("What are the strategic priorities for this company?")
    assert isinstance(result, AnalysisResult)
    assert result.narrative  # non-empty
    assert isinstance(result.sources, list)
    assert isinstance(result.warnings, list)
