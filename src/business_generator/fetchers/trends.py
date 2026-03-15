"""TrendsFetcher — wraps trendspyg with aggressive timeout and all-exception catching.

trendspyg API surface (verified from source at plan-time, v0.4.0):
- download_google_trends_rss(geo='US', output_format='dict', ...) -> List[Dict]
- Each dict contains: trend (str), traffic (str), published (datetime|str|None),
  explore_link (str), and optionally news_articles (List[Dict])
- Raises: DownloadError, RateLimitError, InvalidParameterError (all subclass Exception)
- Has built-in 5-min TTL cache

Strategy: call download_google_trends_rss in asyncio.to_thread wrapped in
asyncio.wait_for(timeout=20s). Catch ALL exceptions — trendspyg wraps an
unofficial Google Trends API with undocumented failure modes.
"""
from __future__ import annotations

import asyncio
from datetime import datetime
from typing import Any

from business_generator.fetchers.base import BaseFetcher, FetchResult, FetchStatus

_TRENDS_TIMEOUT_SECONDS = 20.0  # aggressive — trendspyg can hang


def _fetch_trends_sync(query: str) -> list[tuple[str, dict]]:
    """Synchronous trendspyg call via download_google_trends_rss.

    Returns a list of (document_text, metadata) tuples.
    Called via asyncio.to_thread — must not use any asyncio primitives.

    API surface: download_google_trends_rss returns a List[Dict] where each dict
    has 'trend', 'traffic', 'published', 'explore_link'. We convert each entry
    to a plain-text string for downstream chunking.

    The query parameter is stored in metadata for context but does not filter
    results — trendspyg returns current global trending topics, not query-specific
    time-series (use download_google_trends_csv for query-specific data).
    """
    import trendspyg

    raw: list[dict[str, Any]] = trendspyg.download_google_trends_rss(
        output_format="dict",
        include_images=False,
        include_articles=False,
    )

    results: list[tuple[str, dict]] = []
    for item in raw:
        trend = item.get("trend", "N/A")
        traffic = item.get("traffic", "N/A")
        published = item.get("published", None)
        explore_link = item.get("explore_link", "")

        # Format published timestamp
        if isinstance(published, datetime):
            pub_str = published.isoformat()
        elif published is not None:
            pub_str = str(published)
        else:
            pub_str = ""

        text = (
            f"Google Trend: {trend}\n"
            f"Approximate traffic: {traffic}\n"
            f"Published: {pub_str}\n"
            f"Explore: {explore_link}"
        )
        metadata = {
            "source": "trends",
            "source_url": explore_link,
            "query": query,
            "trend": trend,
            "traffic": traffic,
        }
        results.append((text, metadata))

    return results


class TrendsFetcher(BaseFetcher):
    """Fetcher for Google Trends data via trendspyg.

    Wraps the synchronous trendspyg.download_google_trends_rss in
    asyncio.to_thread + asyncio.wait_for(timeout=20s). Catches ALL exceptions
    so that trendspyg failures never propagate to fetch_all() or block other
    fetchers.
    """

    source_name = "trends"

    async def fetch(self, query: str) -> FetchResult:
        try:
            raw: list[tuple[str, dict]] = await asyncio.wait_for(
                asyncio.to_thread(_fetch_trends_sync, query),
                timeout=_TRENDS_TIMEOUT_SECONDS,
            )
            documents = [doc for doc, _ in raw]
            metadatas = [meta for _, meta in raw]
            if not documents:
                return FetchResult(
                    source=self.source_name,
                    status=FetchStatus.FAILED,
                    error="No trend data returned",
                )
            return FetchResult(
                source=self.source_name,
                status=FetchStatus.SUCCESS,
                documents=documents,
                metadatas=metadatas,
                items_fetched=len(documents),
            )
        except asyncio.TimeoutError:
            return FetchResult(
                source=self.source_name,
                status=FetchStatus.FAILED,
                error=f"timeout after {_TRENDS_TIMEOUT_SECONDS}s",
            )
        except Exception as exc:
            return FetchResult(
                source=self.source_name,
                status=FetchStatus.FAILED,
                error=str(exc),
            )
