"""
Wave 0 test stubs for Phase 4 market data fetchers.

Task 1 tests: FetchStatus, FetchResult, FetchCache, fetch_all.
Task 2 tests: keyword_extractor + Wave 0 stubs for SIGNAL-01..06.
"""
from __future__ import annotations

import asyncio
import dataclasses
import json
import time
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import pytest


# ---------------------------------------------------------------------------
# Task 1: FetchStatus enum
# ---------------------------------------------------------------------------


def test_fetch_status_values():
    from business_generator.fetchers import FetchStatus

    assert FetchStatus.SUCCESS.value == "success"
    assert FetchStatus.PARTIAL.value == "partial"
    assert FetchStatus.FAILED.value == "failed"
    assert FetchStatus.SKIPPED.value == "skipped"


# ---------------------------------------------------------------------------
# Task 1: FetchResult dataclass
# ---------------------------------------------------------------------------


def test_fetch_result_defaults():
    from business_generator.fetchers import FetchResult, FetchStatus

    result = FetchResult(source="newsapi", status=FetchStatus.SUCCESS)
    assert result.source == "newsapi"
    assert result.status == FetchStatus.SUCCESS
    assert result.documents == []
    assert result.metadatas == []
    assert result.error is None
    assert result.items_fetched == 0


def test_fetch_result_full():
    from business_generator.fetchers import FetchResult, FetchStatus

    result = FetchResult(
        source="newsapi",
        status=FetchStatus.SUCCESS,
        documents=["text"],
        metadatas=[{"source_url": ""}],
        items_fetched=1,
    )
    assert result.documents == ["text"]
    assert result.metadatas == [{"source_url": ""}]
    assert result.items_fetched == 1
    assert result.error is None


# ---------------------------------------------------------------------------
# Task 1: BaseFetcher
# ---------------------------------------------------------------------------


def test_base_fetcher_raises_not_implemented():
    from business_generator.fetchers import BaseFetcher

    fetcher = BaseFetcher()
    with pytest.raises(NotImplementedError):
        asyncio.get_event_loop().run_until_complete(fetcher.fetch("test"))


# ---------------------------------------------------------------------------
# Task 1: FetchCache — miss, hit, expired
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_cache_miss(tmp_path):
    from business_generator.fetchers import FetchCache

    cache = FetchCache(tmp_path / "cache.db")
    await cache.initialize()
    result = await cache.get("newsapi", "query:2026-03-15", ttl_seconds=3600)
    assert result is None


@pytest.mark.asyncio
async def test_cache_hit(tmp_path):
    from business_generator.fetchers import FetchCache, FetchResult, FetchStatus

    cache = FetchCache(tmp_path / "cache.db")
    await cache.initialize()

    fetch_result = FetchResult(
        source="newsapi",
        status=FetchStatus.SUCCESS,
        documents=["article text"],
        metadatas=[{"source_url": "https://example.com"}],
        items_fetched=1,
    )
    await cache.set("newsapi", "query:2026-03-15", fetch_result)

    cached = await cache.get("newsapi", "query:2026-03-15", ttl_seconds=3600)
    assert cached is not None
    assert cached["source"] == "newsapi"
    assert cached["status"] == "success"
    assert cached["documents"] == ["article text"]


@pytest.mark.asyncio
async def test_cache_expired(tmp_path):
    from business_generator.fetchers import FetchCache, FetchResult, FetchStatus

    cache = FetchCache(tmp_path / "cache.db")
    await cache.initialize()

    fetch_result = FetchResult(source="newsapi", status=FetchStatus.SUCCESS)
    await cache.set("newsapi", "query:2026-03-15", fetch_result)

    # TTL of 0 means immediately expired
    result = await cache.get("newsapi", "query:2026-03-15", ttl_seconds=0)
    assert result is None


# ---------------------------------------------------------------------------
# Task 1: fetch_all — success, failure, timeout, mixed
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_fetch_all_success():
    from business_generator.fetchers import BaseFetcher, FetchResult, FetchStatus, fetch_all

    class GoodFetcher(BaseFetcher):
        source_name = "newsapi"

        async def fetch(self, query: str) -> FetchResult:
            return FetchResult(source=self.source_name, status=FetchStatus.SUCCESS, items_fetched=5)

    results = await fetch_all("test query", [GoodFetcher()])
    assert len(results) == 1
    assert results[0].status == FetchStatus.SUCCESS


@pytest.mark.asyncio
async def test_fetch_all_partial_failure():
    from business_generator.fetchers import BaseFetcher, FetchResult, FetchStatus, fetch_all

    class GoodFetcher(BaseFetcher):
        source_name = "newsapi"

        async def fetch(self, query: str) -> FetchResult:
            return FetchResult(source=self.source_name, status=FetchStatus.SUCCESS, items_fetched=3)

    class BadFetcher(BaseFetcher):
        source_name = "yfinance"

        async def fetch(self, query: str) -> FetchResult:
            raise ValueError("API error")

    results = await fetch_all("test query", [GoodFetcher(), BadFetcher()])
    assert len(results) == 2
    statuses = {r.source: r.status for r in results}
    assert statuses["newsapi"] == FetchStatus.SUCCESS
    assert statuses["yfinance"] == FetchStatus.FAILED


@pytest.mark.asyncio
async def test_fetch_all_timeout():
    from business_generator.fetchers import BaseFetcher, FetchResult, FetchStatus, fetch_all

    class SlowFetcher(BaseFetcher):
        source_name = "reddit"

        async def fetch(self, query: str) -> FetchResult:
            await asyncio.sleep(10)
            return FetchResult(source=self.source_name, status=FetchStatus.SUCCESS)

    class FastFetcher(BaseFetcher):
        source_name = "newsapi"

        async def fetch(self, query: str) -> FetchResult:
            return FetchResult(source=self.source_name, status=FetchStatus.SUCCESS)

    results = await fetch_all(
        "test query",
        [SlowFetcher(), FastFetcher()],
        timeouts={"reddit": 0.001},
    )
    assert len(results) == 2
    statuses = {r.source: r.status for r in results}
    assert statuses["reddit"] == FetchStatus.FAILED
    assert statuses["newsapi"] == FetchStatus.SUCCESS
    timed_out = next(r for r in results if r.source == "reddit")
    assert timed_out.error == "timeout"


@pytest.mark.asyncio
async def test_fetch_all_all_failed_raises():
    from business_generator.fetchers import BaseFetcher, FetchResult, FetchStatus, fetch_all

    class AlwaysFails(BaseFetcher):
        source_name = "newsapi"

        async def fetch(self, query: str) -> FetchResult:
            raise RuntimeError("down")

    with pytest.raises(RuntimeError, match="All sources failed"):
        await fetch_all("test query", [AlwaysFails()])
