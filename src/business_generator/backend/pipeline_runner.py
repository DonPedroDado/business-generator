"""Async pipeline — yields JSON-serialized StageEvent dicts for all pipeline stages.

Replaces the stub from plan 07-01. Real pipeline:
  fetch (6 sources) -> ingest -> blend (query_fused) -> report (generate_report)

Each stage yields:
  running StageEvent  — immediately before the work starts
  done StageEvent     — on success
  failed StageEvent   — on per-source failure (non-fatal for fetch stages)

On uncaught exception: yields error StageEvent.
On success: yields final 'done' StageEvent with AnalysisResult payload.
"""

from __future__ import annotations

import dataclasses
import json
import time
from enum import Enum
from typing import TYPE_CHECKING, AsyncIterator

if TYPE_CHECKING:
    from business_generator.backend.server import AnalyzeRequest


# ---------------------------------------------------------------------------
# Helpers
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
    import re

    words = re.findall(r"[a-zA-Z]+", question.lower())
    freq: dict[str, int] = {}
    for word in words:
        if word not in _STOP_WORDS and len(word) > 2:
            freq[word] = freq.get(word, 0) + 1

    sorted_words = sorted(freq.items(), key=lambda kv: (-kv[1], kv[0]))
    return [w for w, _ in sorted_words[:5]]


def _make_event(
    stage: str,
    status: str,
    message: str,
    elapsed_s: float,
    payload: dict | None = None,
) -> str:
    """Serialize a stage event to JSON string."""
    return json.dumps(
        {
            "stage": stage,
            "status": status,
            "message": message,
            "elapsed_s": elapsed_s,
            "payload": payload or {},
        }
    )


def _serialize_result(result) -> dict:
    """Serialize AnalysisResult dataclass to a JSON-safe dict."""
    return json.loads(
        json.dumps(
            dataclasses.asdict(result),
            default=lambda o: o.value if isinstance(o, Enum) else str(o),
        )
    )


# ---------------------------------------------------------------------------
# Real pipeline
# ---------------------------------------------------------------------------


async def run_pipeline(request, reddit_client) -> AsyncIterator[str]:
    """Async generator — yields JSON-serialized StageEvent strings.

    Stages:
      news, stock, reddit, edgar, rss, trends (fetch + ingest)
      blend (query_fused)
      report (generate_report)
      done (terminal with AnalysisResult payload)

    On any uncaught exception: yields 'error' event.
    """
    from business_generator.fetchers.news import NewsFetcher
    from business_generator.fetchers.stock import StockFetcher
    from business_generator.fetchers.reddit import RedditFetcher
    from business_generator.fetchers.edgar import EdgarFetcher
    from business_generator.fetchers.rss import RSSFetcher
    from business_generator.fetchers.trends import TrendsFetcher
    from business_generator.fetchers.market_ingestion import ingest_fetch_results
    from business_generator.retrieval.query import query_fused
    from business_generator.report import generate_report
    from business_generator.ingestion.store import get_or_create_market_data_collection
    from business_generator.config import CONFIG_PATH
    from business_generator.config_loader import load_llm_config, validate_llm_config

    start_time = time.monotonic()

    def elapsed() -> float:
        return round(time.monotonic() - start_time, 2)

    question = request.question
    blend_ratio = request.blend_ratio

    keywords = _extract_keywords(question)
    query_str = " ".join(keywords) if keywords else question[:200]

    # Load LLM config once — used by generate_report
    config = load_llm_config(CONFIG_PATH)
    try:
        validate_llm_config(config)
    except Exception as exc:
        yield _make_event("error", "failed", f"LLM config invalid: {exc}", elapsed())
        return

    # ------------------------------------------------------------------
    # Fetch stages — each is independently fault-tolerant
    # ------------------------------------------------------------------

    fetch_stages = [
        ("news", NewsFetcher()),
        ("stock", StockFetcher()),
        ("reddit", RedditFetcher(reddit_client)),
        ("edgar", EdgarFetcher()),
        ("rss", RSSFetcher()),
        ("trends", TrendsFetcher()),
    ]

    all_results = []
    failed_count = 0

    for stage_name, fetcher in fetch_stages:
        yield _make_event(
            stage_name, "running", f"Fetching {stage_name} data...", elapsed()
        )
        try:
            result = await fetcher.fetch(query_str)
            all_results.append(result)
            items = result.items_fetched
            yield _make_event(
                stage_name,
                "done",
                f"{stage_name.capitalize()} data fetched ({items} items)",
                elapsed(),
            )
        except Exception as exc:
            failed_count += 1
            all_results_msg = str(exc)[:120]
            yield _make_event(
                stage_name,
                "failed",
                f"{stage_name.capitalize()} fetch failed: {all_results_msg}",
                elapsed(),
            )

    # Abort if ALL sources failed
    if failed_count == len(fetch_stages):
        yield _make_event(
            "error",
            "failed",
            "All sources failed — cannot proceed with analysis",
            elapsed(),
        )
        return

    # ------------------------------------------------------------------
    # Ingest fetched results into market_data collection
    # ------------------------------------------------------------------
    try:
        market_col = get_or_create_market_data_collection()
        ingest_fetch_results(all_results, market_col)
    except Exception as exc:
        yield _make_event("error", "failed", f"Ingestion failed: {exc}", elapsed())
        return

    # ------------------------------------------------------------------
    # Blend stage — query_fused
    # ------------------------------------------------------------------
    yield _make_event("blend", "running", "Blending market + internal signals...", elapsed())
    try:
        fused_result = query_fused(question, alpha=blend_ratio, k=10)
        chunk_count = len(fused_result.chunks)
        yield _make_event(
            "blend",
            "done",
            f"Blend complete — {chunk_count} chunks retrieved",
            elapsed(),
        )
    except Exception as exc:
        yield _make_event("blend", "failed", f"Blend failed: {exc}", elapsed())
        yield _make_event("error", "failed", str(exc), elapsed())
        return

    # ------------------------------------------------------------------
    # Report stage — generate_report
    # ------------------------------------------------------------------
    yield _make_event("report", "running", "Generating analysis report...", elapsed())
    try:
        analysis_result = generate_report(fused_result, question, config)
        result_payload = _serialize_result(analysis_result)
        yield _make_event(
            "report",
            "done",
            "Report generated",
            elapsed(),
            payload=result_payload,
        )
    except Exception as exc:
        yield _make_event("report", "failed", f"Report failed: {exc}", elapsed())
        yield _make_event("error", "failed", str(exc), elapsed())
        return

    # ------------------------------------------------------------------
    # Terminal done event
    # ------------------------------------------------------------------
    yield _make_event(
        "done",
        "done",
        "Pipeline complete",
        elapsed(),
        payload=result_payload,
    )
