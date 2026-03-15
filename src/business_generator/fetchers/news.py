"""NewsFetcher — newsapi-python /everything endpoint, asyncio.to_thread wrapped."""
from __future__ import annotations

import asyncio
import os

from business_generator.fetchers.base import BaseFetcher, FetchResult, FetchStatus


class NewsFetcher(BaseFetcher):
    """Fetch news articles from NewsAPI.org via newsapi-python.

    Wraps the synchronous NewsApiClient in asyncio.to_thread for
    non-blocking use in async contexts.

    Args:
        api_key: NewsAPI key. Falls back to NEWS_API_KEY env var if None.
    """

    source_name = "newsapi"

    def __init__(self, api_key: str | None = None) -> None:
        self._api_key = api_key or os.environ.get("NEWS_API_KEY")

    def _fetch_sync(self, query: str) -> FetchResult:
        from newsapi import NewsApiClient

        client = NewsApiClient(api_key=self._api_key)
        response = client.get_everything(
            q=query, language="en", sort_by="relevancy", page_size=20
        )
        articles = response.get("articles") or []
        documents: list[str] = []
        metadatas: list[dict] = []
        for article in articles:
            title = article.get("title") or ""
            description = article.get("description") or ""
            text = f"{title}\n\n{description}".strip()
            if not text:
                continue
            documents.append(text)
            metadatas.append(
                {
                    "source": "newsapi",
                    "source_url": article.get("url") or "",
                    "title": title,
                    "published_at": article.get("publishedAt") or "",
                }
            )
        return FetchResult(
            source=self.source_name,
            status=FetchStatus.SUCCESS,
            documents=documents,
            metadatas=metadatas,
            items_fetched=len(documents),
        )

    async def fetch(self, query: str) -> FetchResult:
        if not self._api_key:
            return FetchResult(
                source=self.source_name,
                status=FetchStatus.SKIPPED,
                error="NEWS_API_KEY not configured",
            )
        try:
            return await asyncio.to_thread(self._fetch_sync, query)
        except Exception as exc:
            return FetchResult(
                source=self.source_name,
                status=FetchStatus.FAILED,
                error=str(exc),
            )
