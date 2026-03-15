"""RSSFetcher — httpx async fetch + feedparser parse, multi-URL support."""
from __future__ import annotations

import asyncio

import feedparser
import httpx

from business_generator.fetchers.base import BaseFetcher, FetchResult, FetchStatus


class RSSFetcher(BaseFetcher):
    """Fetch and parse RSS/Atom feeds using httpx + feedparser.

    Accepts a list of feed URLs. Returns:
    - SUCCESS when all URLs return entries
    - PARTIAL when some URLs succeed and some fail
    - FAILED when all URLs fail
    - SKIPPED when no URLs are configured

    The query parameter is accepted for interface consistency but is not used
    for filtering — RSS feeds return fixed content.

    Args:
        feed_urls: List of RSS/Atom feed URLs to fetch.
    """

    source_name = "rss"

    def __init__(self, feed_urls: list[str] | None = None) -> None:
        self._feed_urls = feed_urls or []

    async def _fetch_one(
        self, url: str, timeout: float = 15.0
    ) -> list[tuple[str, dict]]:
        """Fetch and parse one RSS URL.

        Returns a list of (document_text, metadata) tuples.
        Raises httpx or feedparser exceptions on failure.
        """
        async with httpx.AsyncClient(timeout=timeout) as client:
            response = await client.get(url)
            response.raise_for_status()

        feed = await asyncio.to_thread(feedparser.parse, response.text)
        results: list[tuple[str, dict]] = []
        for entry in feed.entries:
            title = entry.get("title") or ""
            summary = entry.get("summary") or ""
            text = f"{title}\n\n{summary}".strip()
            if not text:
                continue
            results.append(
                (
                    text,
                    {
                        "source": "rss",
                        "source_url": entry.get("link") or "",
                        "title": title,
                        "published_at": str(entry.get("published") or ""),
                        "feed_url": url,
                    },
                )
            )
        return results

    async def fetch(self, query: str) -> FetchResult:
        if not self._feed_urls:
            return FetchResult(
                source=self.source_name,
                status=FetchStatus.SKIPPED,
                error="No RSS feed URLs configured",
            )

        documents: list[str] = []
        metadatas: list[dict] = []
        errors: list[str] = []

        for url in self._feed_urls:
            try:
                entries = await self._fetch_one(url)
                for doc, meta in entries:
                    documents.append(doc)
                    metadatas.append(meta)
            except Exception as exc:
                errors.append(f"{url}: {exc}")

        if not documents and errors:
            return FetchResult(
                source=self.source_name,
                status=FetchStatus.FAILED,
                error="; ".join(errors),
            )

        status = FetchStatus.PARTIAL if errors else FetchStatus.SUCCESS
        return FetchResult(
            source=self.source_name,
            status=status,
            documents=documents,
            metadatas=metadatas,
            items_fetched=len(documents),
            error="; ".join(errors) if errors else None,
        )
