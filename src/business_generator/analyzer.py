"""Analyzer SDK stub — public API contract for Phase 8 implementation.

This module defines the locked public interface for the Analyzer class and its
return types. Phase 8 fills in the NotImplementedError bodies; signatures must
remain identical.

SDK-03: API contract established here before implementation.

Exports:
    Analyzer     — LLM-backed analysis engine (stub)
    AnalysisResult — Structured return type from Analyzer.analyze()
    SourceRef    — A single attributed source for a claim in the narrative
    ChartSpec    — Specification for a chart to be rendered in the report
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

from business_generator.config_loader import ConfigError, validate_llm_config  # noqa: F401


# ---------------------------------------------------------------------------
# Result dataclasses
# ---------------------------------------------------------------------------


@dataclass
class SourceRef:
    """A single attributed source for a claim in the analysis narrative."""

    doc_id: str
    excerpt: str
    source_label: str  # filename or URL displayed to the user


@dataclass
class ChartSpec:
    """Specification for a chart to be rendered in the report."""

    chart_type: str  # e.g. "line", "bar", "sentiment_timeline"
    title: str
    data: dict  # provider-agnostic chart data payload


@dataclass
class AnalysisResult:
    """Structured return type from Analyzer.analyze().

    Attributes:
        narrative:    Plain-text analysis answering the user's question.
        sources:      List of source attributions used in the narrative.
        charts_data:  List of chart specifications for the report renderer.
        warnings:     Passthrough warnings from FusedResult (e.g., collection empty, alpha adjusted).
    """

    narrative: str
    sources: list[SourceRef] = field(default_factory=list)
    charts_data: list[ChartSpec] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


# ---------------------------------------------------------------------------
# Analyzer class
# ---------------------------------------------------------------------------


class Analyzer:
    """LLM-backed analysis engine.

    Validates configuration eagerly at construction time so callers discover
    bad config immediately — never deferred to analyze().

    Phase 8 fills in the analyze() body. The signature is locked here.

    Args:
        provider:          LLM provider name (e.g. 'openai', 'anthropic', 'ollama').
        api_key:           API key for the provider. Empty string raises ConfigError.
        model:             Model identifier (e.g. 'gpt-4o', 'claude-3-5-sonnet-20241022').
        temperature:       Sampling temperature (default 0.3).
        max_tokens:        Maximum tokens in the completion (default 2000).
        timeout_seconds:   Request timeout in seconds (default 60).
        base_url:          Custom base URL for the provider API (default None).
        blend_ratio:       Weight for blending retrieval scores (default 0.5).

    Raises:
        ConfigError: If provider, api_key, or model are missing/empty at __init__.
    """

    def __init__(
        self,
        provider: str,
        api_key: str,
        model: str,
        temperature: float = 0.3,
        max_tokens: int = 2000,
        timeout_seconds: int = 60,
        base_url: Optional[str] = None,
        blend_ratio: float = 0.5,
    ) -> None:
        self._config: dict = {
            "provider": provider,
            "api_key": api_key,
            "model": model,
            "temperature": temperature,
            "max_tokens": max_tokens,
            "timeout_seconds": timeout_seconds,
            "blend_ratio": blend_ratio,
        }
        if base_url is not None:
            self._config["base_url"] = base_url

        # For non-ollama providers, an empty api_key must be rejected immediately.
        # validate_llm_config only checks key presence, not empty values — we check
        # here so that ConfigError fires at __init__ as the contract requires.
        if provider != "ollama" and not api_key:
            raise ConfigError(
                f"LLM config missing required keys: api_key.\n"
                "Set in data/config.json or via environment variables.\n"
                '{"provider": "openai", "model": "gpt-4o", "api_key": "sk-..."}'
            )

        # Validate immediately — raises ConfigError if required keys are missing/empty.
        # For provider=ollama with empty api_key, validate_llm_config sets it to 'ollama'.
        validate_llm_config(self._config)

    def analyze(self, question: str) -> AnalysisResult:
        """Analyze a question using the configured LLM and retrieved documents.

        Args:
            question: Natural-language question to answer about the company.

        Returns:
            AnalysisResult with narrative, source attributions, and chart specs.

        Raises:
            NotImplementedError: Phase 8 fills in this body.
        """
        raise NotImplementedError("Phase 8 implementation")
