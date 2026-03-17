"""Analyzer SDK — public API for Phase 8 implementation.

This module defines the locked public interface for the Analyzer class and its
return types. analyze() is implemented here; signatures remain identical to the
Phase 3 contract.

SDK-02: analyze() returns a fully-typed AnalysisResult.
SDK-03: API contract (signatures, errors, types) locked in Phase 3.
SDK-04: AsyncAnalyzer exposes an awaitable analyze() method.

Exports:
    Analyzer         — LLM-backed analysis engine
    AsyncAnalyzer    — Async variant for callers with an existing event loop
    AnalysisResult   — Structured return type from Analyzer.analyze()
    SourceRef        — A single attributed source for a claim in the narrative
    ChartSpec        — Specification for a chart to be rendered in the report
    _deserialize_result — Helper to reconstruct AnalysisResult from raw dict
"""
from __future__ import annotations

import asyncio
import re
from dataclasses import dataclass, field
from typing import Optional

from business_generator.config_loader import ConfigError, validate_llm_config  # noqa: F401


# ---------------------------------------------------------------------------
# nest_asyncio sentinel — applied once per process when a running loop is found
# ---------------------------------------------------------------------------

_NEST_APPLIED = False


def _ensure_nest_asyncio() -> None:
    """Apply nest_asyncio if an event loop is already running (e.g. Jupyter).

    Uses a module-level sentinel so nest_asyncio.apply() is called at most once.
    Safe to call from any context — does nothing when no loop is running.
    """
    global _NEST_APPLIED
    if _NEST_APPLIED:
        return
    try:
        loop = asyncio.get_event_loop()
        if loop.is_running():
            import nest_asyncio
            nest_asyncio.apply()
            _NEST_APPLIED = True
    except RuntimeError:
        pass  # No current event loop — asyncio.run() will create one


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
# Deserialization helper
# ---------------------------------------------------------------------------


def _deserialize_result(payload: dict) -> AnalysisResult:
    """Reconstruct an AnalysisResult from a raw dict (e.g. from LLM JSON response).

    Args:
        payload: Dict with keys narrative, sources, charts_data, warnings.

    Returns:
        Fully-typed AnalysisResult with nested SourceRef and ChartSpec instances.
    """
    return AnalysisResult(
        narrative=payload["narrative"],
        sources=[SourceRef(**s) for s in payload.get("sources", [])],
        charts_data=[ChartSpec(**c) for c in payload.get("charts_data", [])],
        warnings=payload.get("warnings", []),
    )


# ---------------------------------------------------------------------------
# Keyword extraction (copied verbatim from pipeline_runner.py to avoid
# circular imports — backend/ must not be imported by the SDK root)
# ---------------------------------------------------------------------------

_STOP_WORDS = frozenset(
    {
        "a", "an", "the", "and", "or", "but", "in", "on", "at", "to", "for",
        "of", "with", "by", "from", "is", "are", "was", "were", "be", "been",
        "being", "have", "has", "had", "do", "does", "did", "will", "would",
        "shall", "should", "may", "might", "must", "can", "could", "into",
        "through", "during", "before", "after", "above", "below", "up", "down",
        "out", "off", "over", "under", "again", "then", "once", "here", "there",
        "when", "where", "why", "how", "what", "which", "who", "whom", "this",
        "that", "these", "those", "i", "me", "my", "we", "our", "you", "your",
        "it", "its", "they", "their", "them", "we", "us", "not", "no", "so",
        "if", "as", "about", "any", "some", "such", "than", "too", "very",
    }
)


def _extract_keywords(question: str) -> list[str]:
    """Extract top 5 keywords from a question using simple word frequency.

    Excludes stop words. Returns list of up to 5 words sorted by frequency desc.
    """
    words = re.findall(r"[a-zA-Z]+", question.lower())
    freq: dict[str, int] = {}
    for word in words:
        if word not in _STOP_WORDS and len(word) > 2:
            freq[word] = freq.get(word, 0) + 1

    sorted_words = sorted(freq.items(), key=lambda kv: (-kv[1], kv[0]))
    return [w for w, _ in sorted_words[:5]]


# ---------------------------------------------------------------------------
# Analyzer class
# ---------------------------------------------------------------------------


class Analyzer:
    """LLM-backed analysis engine.

    Validates configuration eagerly at construction time so callers discover
    bad config immediately — never deferred to analyze().

    Phase 8 implementation: analyze() delegates to _run_pipeline() which
    calls the full pipeline (fetch -> ingest -> blend -> generate_report)
    using self._config — NOT the disk config file.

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

    async def _run_pipeline(self, question: str) -> AnalysisResult:
        """Execute the full analysis pipeline asynchronously.

        Steps:
          1. Extract keywords from the question for market data fetch queries.
          2. Fetch market data from all sources (Reddit degrades gracefully with None client).
          3. Ingest fetched results into the market_data ChromaDB collection.
          4. Blend-retrieve chunks using query_fused() with self._config['blend_ratio'].
          5. Generate the report via generate_report() using self._config — NOT disk config.

        Args:
            question: Natural-language question to answer about the company.

        Returns:
            AnalysisResult with narrative, source attributions, and chart specs.
        """
        from business_generator.fetchers.news import NewsFetcher
        from business_generator.fetchers.stock import StockFetcher
        from business_generator.fetchers.reddit import RedditFetcher
        from business_generator.fetchers.edgar import EdgarFetcher
        from business_generator.fetchers.rss import RSSFetcher
        from business_generator.fetchers.trends import TrendsFetcher
        from business_generator.fetchers.market_ingestion import ingest_fetch_results
        from business_generator.ingestion.store import get_or_create_market_data_collection
        from business_generator.retrieval.query import query_fused
        from business_generator.report import generate_report

        keywords = _extract_keywords(question)
        query_str = " ".join(keywords) if keywords else question[:200]

        # Build fetchers — RedditFetcher receives None client, degrades gracefully
        # per Phase 04-04 fault-tolerance pattern (constructor injection, no asyncpraw import)
        fetchers = [
            NewsFetcher(),
            StockFetcher(),
            RedditFetcher(None),
            EdgarFetcher(),
            RSSFetcher(),
            TrendsFetcher(),
        ]

        # Fetch market data — per-source fault tolerance; at least one must succeed
        fetch_results = []
        failed_count = 0
        for fetcher in fetchers:
            try:
                result = await fetcher.fetch(query_str)
                fetch_results.append(result)
            except Exception:
                failed_count += 1

        if failed_count == len(fetchers):
            raise RuntimeError("All sources failed — cannot proceed with analysis")

        # Ingest into market_data ChromaDB collection
        market_col = get_or_create_market_data_collection()
        ingest_fetch_results(fetch_results, market_col)

        # Blend retrieval — uses self._config (not disk config)
        blend_ratio = self._config.get("blend_ratio", 0.5)
        fused_result = query_fused(question, alpha=blend_ratio, k=10)

        # Generate report — passes self._config directly (NOT load_llm_config(CONFIG_PATH))
        return generate_report(fused_result, question, self._config)

    def analyze(self, question: str) -> AnalysisResult:
        """Analyze a question using the configured LLM and retrieved documents.

        Detects a running event loop (Jupyter notebook) and applies nest_asyncio
        once so nested asyncio.run() calls work without RuntimeError.

        In normal script contexts (no running loop) asyncio.run() creates a
        fresh event loop as usual.

        If _run_pipeline is mocked (e.g. in unit tests) and returns an
        AnalysisResult directly (not a coroutine), the result is returned
        as-is — no asyncio.run() wrapping needed.

        Args:
            question: Natural-language question to answer about the company.

        Returns:
            AnalysisResult with narrative, source attributions, and chart specs.
        """
        _ensure_nest_asyncio()
        result = self._run_pipeline(question)
        # If _run_pipeline is a real coroutine, run it. If it's mocked to return
        # the result directly (unit tests), return immediately.
        if asyncio.iscoroutine(result):
            return asyncio.run(result)
        return result  # type: ignore[return-value]


# ---------------------------------------------------------------------------
# AsyncAnalyzer — async variant for callers with an existing event loop
# ---------------------------------------------------------------------------


class AsyncAnalyzer(Analyzer):
    """Async variant of Analyzer for callers with an existing event loop.

    Usage (e.g. in FastAPI handler):
        az = AsyncAnalyzer(provider='openai', api_key='sk-...', model='gpt-4o')
        result = await az.analyze('What are the strategic priorities?')
    """

    async def analyze(self, question: str) -> AnalysisResult:  # type: ignore[override]
        """Async variant — awaitable, does not use asyncio.run()."""
        return await self._run_pipeline(question)
