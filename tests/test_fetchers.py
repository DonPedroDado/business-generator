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
# Helpers
# ---------------------------------------------------------------------------


def _make_llm_response(content: str) -> MagicMock:
    """Build a MagicMock that mimics a litellm completion response."""
    mock = MagicMock()
    mock.choices[0].message.content = content
    return mock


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


# ---------------------------------------------------------------------------
# Task 2: keyword_extractor unit tests
# ---------------------------------------------------------------------------


_VALID_LLM_CONFIG = {
    "provider": "openai",
    "model": "gpt-4o",
    "api_key": "sk-test",
}


def test_keyword_extraction_returns_list():
    """extract_keywords returns a list of strings from LLM JSON array."""
    from business_generator.fetchers.keyword_extractor import extract_keywords

    mock_response = _make_llm_response(
        '["Southeast Asia markets", "emerging economy", "ASEAN growth"]'
    )
    with patch("business_generator.fetchers.keyword_extractor.load_llm_config", return_value=_VALID_LLM_CONFIG), \
         patch("business_generator.fetchers.keyword_extractor.validate_llm_config"), \
         patch("litellm.completion", return_value=mock_response):
        result = extract_keywords("Should we expand into Southeast Asia?")

    assert isinstance(result, list)
    assert len(result) == 3
    assert all(isinstance(kw, str) for kw in result)
    assert "Southeast Asia markets" in result


def test_keyword_extraction_respects_max():
    """extract_keywords respects max_keywords limit."""
    from business_generator.fetchers.keyword_extractor import extract_keywords

    mock_response = _make_llm_response(
        '["term1", "term2", "term3", "term4", "term5"]'
    )
    with patch("business_generator.fetchers.keyword_extractor.load_llm_config", return_value=_VALID_LLM_CONFIG), \
         patch("business_generator.fetchers.keyword_extractor.validate_llm_config"), \
         patch("litellm.completion", return_value=mock_response):
        result = extract_keywords("Some question", max_keywords=2)

    assert len(result) <= 2


def test_ticker_extraction_returns_list():
    """extract_tickers returns list of uppercase ticker strings."""
    from business_generator.fetchers.keyword_extractor import extract_tickers

    mock_response = _make_llm_response('["AAPL", "MSFT"]')
    with patch("business_generator.fetchers.keyword_extractor.load_llm_config", return_value=_VALID_LLM_CONFIG), \
         patch("business_generator.fetchers.keyword_extractor.validate_llm_config"), \
         patch("litellm.completion", return_value=mock_response):
        result = extract_tickers("Comparing Apple and Microsoft in cloud")

    assert result == ["AAPL", "MSFT"]


def test_ticker_extraction_empty_list():
    """extract_tickers returns empty list when LLM returns empty JSON array."""
    from business_generator.fetchers.keyword_extractor import extract_tickers

    mock_response = _make_llm_response("[]")
    with patch("business_generator.fetchers.keyword_extractor.load_llm_config", return_value=_VALID_LLM_CONFIG), \
         patch("business_generator.fetchers.keyword_extractor.validate_llm_config"), \
         patch("litellm.completion", return_value=mock_response):
        result = extract_tickers("A question with no relevant public companies")

    assert result == []


def test_keyword_extraction_raises_config_error_on_bad_config(tmp_path, monkeypatch):
    """extract_keywords raises ConfigError when LLM config is invalid."""
    import os
    from business_generator.config_loader import ConfigError
    from business_generator.fetchers.keyword_extractor import extract_keywords

    # Point to a non-existent config file and clear env vars
    monkeypatch.setenv("LLM_PROVIDER", "openai")
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.delenv("LLM_MODEL", raising=False)
    # Patch CONFIG_PATH to a path with no config file
    import business_generator.fetchers.keyword_extractor as ke
    monkeypatch.setattr(ke, "_CONFIG_PATH", tmp_path / "no_config.json")

    with pytest.raises(ConfigError):
        extract_keywords("test question")


# ---------------------------------------------------------------------------
# Task 2: Wave 0 stubs for SIGNAL-01..06 — marked xfail (filled in by 04-02..05)
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_news_fetcher(mock_newsapi_client):
    """NewsFetcher returns SUCCESS with 1 article when API call succeeds."""
    from business_generator.fetchers.news import NewsFetcher
    from business_generator.fetchers import FetchResult, FetchStatus

    with patch("newsapi.NewsApiClient", return_value=mock_newsapi_client):
        fetcher = NewsFetcher(api_key="valid_key")
        result = await fetcher.fetch("Southeast Asia markets")

    assert isinstance(result, FetchResult)
    assert result.status == FetchStatus.SUCCESS
    assert result.items_fetched == 1
    assert len(result.documents) == 1
    assert result.documents[0] == "Test Article\n\nTest article description for market research."
    assert result.metadatas[0]["source_url"] is not None
    assert result.metadatas[0]["source_url"] == "https://example.com/news/1"
    assert result.metadatas[0]["source"] == "newsapi"
    assert result.metadatas[0]["published_at"] == "2026-03-15T00:00:00Z"


@pytest.mark.asyncio
async def test_news_fetcher_no_key(monkeypatch):
    """NewsFetcher with no api_key and no env var returns SKIPPED."""
    from business_generator.fetchers.news import NewsFetcher
    from business_generator.fetchers import FetchStatus

    monkeypatch.delenv("NEWS_API_KEY", raising=False)
    fetcher = NewsFetcher(api_key=None)
    result = await fetcher.fetch("test query")

    assert result.status == FetchStatus.SKIPPED
    assert result.error == "NEWS_API_KEY not configured"


@pytest.mark.asyncio
async def test_news_fetcher_api_error(monkeypatch):
    """NewsFetcher returns FAILED when the NewsAPI call raises an exception."""
    from business_generator.fetchers.news import NewsFetcher
    from business_generator.fetchers import FetchStatus

    mock_client = MagicMock()
    mock_client.get_everything.side_effect = Exception("API quota exceeded")

    with patch("newsapi.NewsApiClient", return_value=mock_client):
        fetcher = NewsFetcher(api_key="valid_key")
        result = await fetcher.fetch("test query")

    assert result.status == FetchStatus.FAILED
    assert "API quota exceeded" in result.error


@pytest.mark.asyncio
async def test_rss_fetcher(sample_rss_xml):
    """RSSFetcher returns SUCCESS with 2 entries when httpx fetch succeeds."""
    from business_generator.fetchers.rss import RSSFetcher
    from business_generator.fetchers import FetchResult, FetchStatus

    mock_response = MagicMock()
    mock_response.text = sample_rss_xml
    mock_response.raise_for_status = MagicMock()

    mock_client = AsyncMock()
    mock_client.get = AsyncMock(return_value=mock_response)
    mock_client.__aenter__ = AsyncMock(return_value=mock_client)
    mock_client.__aexit__ = AsyncMock(return_value=None)

    with patch("httpx.AsyncClient", return_value=mock_client):
        fetcher = RSSFetcher(feed_urls=["https://example.com/feed.rss"])
        result = await fetcher.fetch("test query")

    assert isinstance(result, FetchResult)
    assert result.status == FetchStatus.SUCCESS
    assert result.items_fetched == 2
    assert len(result.documents) == 2
    # Documents contain title and description (summary in feedparser)
    assert "Market Expansion Opportunities in ASEAN" in result.documents[0]
    assert "Regional Economic Outlook" in result.documents[1]
    # No None values in metadatas
    for meta in result.metadatas:
        for v in meta.values():
            assert v is not None


@pytest.mark.asyncio
async def test_rss_fetcher_empty_urls():
    """RSSFetcher with empty feed_urls returns SKIPPED."""
    from business_generator.fetchers.rss import RSSFetcher
    from business_generator.fetchers import FetchStatus

    fetcher = RSSFetcher(feed_urls=[])
    result = await fetcher.fetch("test query")

    assert result.status == FetchStatus.SKIPPED
    assert result.error == "No RSS feed URLs configured"


@pytest.mark.asyncio
async def test_rss_fetcher_partial(sample_rss_xml):
    """RSSFetcher returns PARTIAL when one URL succeeds and one raises an httpx error."""
    import httpx
    from business_generator.fetchers.rss import RSSFetcher
    from business_generator.fetchers import FetchStatus

    mock_response = MagicMock()
    mock_response.text = sample_rss_xml
    mock_response.raise_for_status = MagicMock()

    call_count = 0

    async def get_side_effect(url, **kwargs):
        nonlocal call_count
        call_count += 1
        if call_count == 1:
            return mock_response
        raise httpx.HTTPError("connection refused")

    mock_client = AsyncMock()
    mock_client.get = get_side_effect
    mock_client.__aenter__ = AsyncMock(return_value=mock_client)
    mock_client.__aexit__ = AsyncMock(return_value=None)

    with patch("httpx.AsyncClient", return_value=mock_client):
        fetcher = RSSFetcher(
            feed_urls=["https://good.example.com/feed", "https://bad.example.com/feed"]
        )
        result = await fetcher.fetch("test query")

    assert result.status == FetchStatus.PARTIAL
    assert result.items_fetched > 0


@pytest.mark.asyncio
async def test_stock_fetcher():
    """StockFetcher returns SUCCESS with items_fetched==1 when yf.Ticker.history succeeds."""
    from business_generator.fetchers.stock import StockFetcher
    from business_generator.fetchers import FetchResult, FetchStatus

    _doc = "AAPL price history (1y):\nDate,Open,High,Low,Close,Volume\n2026-01-01,150.00,155.00,148.00,153.00,1000000\n"
    _meta = {"source": "yfinance", "ticker": "AAPL", "source_url": "", "period": "1y"}

    with patch("asyncio.to_thread", return_value=(_doc, _meta)):
        fetcher = StockFetcher(tickers=["AAPL"])
        result = await fetcher.fetch("test query")

    assert isinstance(result, FetchResult)
    assert result.status == FetchStatus.SUCCESS
    assert result.items_fetched == 1
    assert len(result.documents) == 1
    assert result.metadatas[0]["ticker"] == "AAPL"
    assert result.metadatas[0]["source"] == "yfinance"
    # No None values in metadata
    for v in result.metadatas[0].values():
        assert v is not None


@pytest.mark.asyncio
async def test_stock_fetcher_empty_tickers():
    """StockFetcher with no tickers returns SKIPPED."""
    from business_generator.fetchers.stock import StockFetcher
    from business_generator.fetchers import FetchStatus

    fetcher = StockFetcher(tickers=[])
    result = await fetcher.fetch("test query")

    assert result.status == FetchStatus.SKIPPED
    assert result.error == "No tickers configured"


@pytest.mark.asyncio
async def test_stock_fetcher_partial():
    """StockFetcher returns PARTIAL when one ticker succeeds, one raises ValueError."""
    from business_generator.fetchers.stock import StockFetcher
    from business_generator.fetchers import FetchStatus

    _doc = "AAPL price history (1y):\nDate,Open,High,Low,Close\n"
    _meta = {"source": "yfinance", "ticker": "AAPL", "source_url": "", "period": "1y"}

    call_count = 0

    async def mock_to_thread(fn, *args, **kwargs):
        nonlocal call_count
        call_count += 1
        if call_count == 1:
            return (_doc, _meta)
        raise ValueError("No price history for MSFT")

    with patch("asyncio.to_thread", side_effect=mock_to_thread):
        fetcher = StockFetcher(tickers=["AAPL", "MSFT"])
        result = await fetcher.fetch("test query")

    assert result.status == FetchStatus.PARTIAL
    assert result.items_fetched == 1
    assert "MSFT" in result.error


@pytest.mark.asyncio
async def test_stock_fetcher_all_fail():
    """StockFetcher returns FAILED when all tickers raise."""
    from business_generator.fetchers.stock import StockFetcher
    from business_generator.fetchers import FetchStatus

    async def mock_to_thread(fn, *args, **kwargs):
        raise ValueError("No data")

    with patch("asyncio.to_thread", side_effect=mock_to_thread):
        fetcher = StockFetcher(tickers=["AAPL", "MSFT"])
        result = await fetcher.fetch("test query")

    assert result.status == FetchStatus.FAILED
    assert result.items_fetched == 0


@pytest.mark.asyncio
async def test_edgar_fetcher(mock_edgar_company):
    """EdgarFetcher returns SUCCESS with items_fetched>=1 when Company returns filings."""
    from business_generator.fetchers.edgar import EdgarFetcher
    from business_generator.fetchers import FetchResult, FetchStatus

    with patch("business_generator.fetchers.edgar.set_identity"), \
         patch("business_generator.fetchers.edgar.Company", return_value=mock_edgar_company):
        fetcher = EdgarFetcher(tickers=["AAPL"], edgar_identity="Test test@example.com")
        result = await fetcher.fetch("test query")

    assert isinstance(result, FetchResult)
    assert result.status == FetchStatus.SUCCESS
    assert result.items_fetched >= 1
    assert result.metadatas[0]["source"] == "edgar"
    assert result.metadatas[0]["ticker"] == "AAPL"
    # No None values in metadata
    for v in result.metadatas[0].values():
        assert v is not None


@pytest.mark.asyncio
async def test_edgar_fetcher_no_identity(monkeypatch):
    """EdgarFetcher with no edgar_identity and no env var returns SKIPPED."""
    from business_generator.fetchers.edgar import EdgarFetcher
    from business_generator.fetchers import FetchStatus

    monkeypatch.delenv("EDGAR_IDENTITY", raising=False)
    fetcher = EdgarFetcher(tickers=["AAPL"], edgar_identity=None)
    result = await fetcher.fetch("test query")

    assert result.status == FetchStatus.SKIPPED
    assert result.error == "EDGAR_IDENTITY not configured"


@pytest.mark.asyncio
async def test_edgar_fetcher_no_tickers():
    """EdgarFetcher with no tickers returns SKIPPED."""
    from business_generator.fetchers.edgar import EdgarFetcher
    from business_generator.fetchers import FetchStatus

    with patch("business_generator.fetchers.edgar.set_identity"):
        fetcher = EdgarFetcher(tickers=[], edgar_identity="Test test@test.com")
        result = await fetcher.fetch("test query")

    assert result.status == FetchStatus.SKIPPED
    assert result.error == "No tickers configured"


@pytest.mark.asyncio
async def test_reddit_fetcher(mock_reddit_instance):
    """RedditFetcher returns SUCCESS with 1 post when mock reddit instance is provided."""
    from business_generator.fetchers.reddit import RedditFetcher
    from business_generator.fetchers import FetchResult, FetchStatus

    fetcher = RedditFetcher(reddit=mock_reddit_instance)
    result = await fetcher.fetch("Southeast Asia markets")

    assert isinstance(result, FetchResult)
    assert result.status == FetchStatus.SUCCESS
    assert result.items_fetched == 1
    assert len(result.documents) == 1
    # Document format: "title\n\nselftext".strip()
    assert result.documents[0] == "Test Reddit Post\n\nTest post content about market trends."
    # Metadata checks
    assert result.metadatas[0]["source"] == "reddit"
    assert result.metadatas[0]["source_url"] == "https://reddit.com/r/test/1"
    assert result.metadatas[0]["title"] == "Test Reddit Post"
    assert isinstance(result.metadatas[0]["score"], int)
    assert result.metadatas[0]["score"] == 10
    # No None values in metadata
    for v in result.metadatas[0].values():
        assert v is not None


@pytest.mark.asyncio
async def test_reddit_fetcher_no_client():
    """RedditFetcher with reddit=None returns SKIPPED."""
    from business_generator.fetchers.reddit import RedditFetcher
    from business_generator.fetchers import FetchStatus

    fetcher = RedditFetcher(reddit=None)
    result = await fetcher.fetch("any query")

    assert result.status == FetchStatus.SKIPPED
    assert result.error == "Reddit client not configured"


@pytest.mark.asyncio
async def test_reddit_fetcher_exception(mock_reddit_instance):
    """RedditFetcher returns FAILED when subreddit raises an exception."""
    from business_generator.fetchers.reddit import RedditFetcher
    from business_generator.fetchers import FetchStatus
    from unittest.mock import AsyncMock

    mock_reddit_instance.subreddit = AsyncMock(side_effect=Exception("Reddit API error"))
    fetcher = RedditFetcher(reddit=mock_reddit_instance)
    result = await fetcher.fetch("any query")

    assert result.status == FetchStatus.FAILED
    assert "Reddit API error" in result.error


@pytest.mark.asyncio
async def test_reddit_compound_rate_limit(mock_reddit_instance):
    """5 sequential RedditFetcher.fetch() calls all return SUCCESS without asyncio errors."""
    from business_generator.fetchers.reddit import RedditFetcher
    from business_generator.fetchers import FetchStatus

    fetcher = RedditFetcher(reddit=mock_reddit_instance)
    for _ in range(5):
        result = await fetcher.fetch("query")
        assert result.status == FetchStatus.SUCCESS


@pytest.mark.asyncio
async def test_trends_fetcher_degradation():
    """TrendsFetcher returns SUCCESS when _fetch_trends_sync returns trend data."""
    from business_generator.fetchers.trends import TrendsFetcher
    from business_generator.fetchers import FetchResult, FetchStatus

    _trend_data = [
        (
            "Google Trends: Southeast Asia markets interest over time: high",
            {"source": "trends", "source_url": "", "query": "test"},
        )
    ]

    with patch("asyncio.to_thread", return_value=_trend_data):
        fetcher = TrendsFetcher()
        result = await fetcher.fetch("test")

    assert isinstance(result, FetchResult)
    assert result.status == FetchStatus.SUCCESS
    assert result.items_fetched == 1
    assert len(result.documents) == 1
    assert result.metadatas[0]["source"] == "trends"
    assert result.metadatas[0]["source_url"] == ""


@pytest.mark.asyncio
async def test_trends_timeout():
    """TrendsFetcher returns FAILED with 'timeout' error on asyncio.TimeoutError."""
    from business_generator.fetchers.trends import TrendsFetcher
    from business_generator.fetchers import FetchResult, FetchStatus

    with patch("asyncio.wait_for", side_effect=asyncio.TimeoutError):
        fetcher = TrendsFetcher()
        result = await fetcher.fetch("test query")

    assert isinstance(result, FetchResult)
    assert result.status == FetchStatus.FAILED
    assert "timeout" in result.error.lower()


@pytest.mark.asyncio
async def test_trends_http_error():
    """TrendsFetcher returns FAILED when _fetch_trends_sync raises an HTTP error."""
    from business_generator.fetchers.trends import TrendsFetcher
    from business_generator.fetchers import FetchResult, FetchStatus

    with patch("asyncio.to_thread", side_effect=Exception("HTTP 429")):
        fetcher = TrendsFetcher()
        result = await fetcher.fetch("test query")

    assert isinstance(result, FetchResult)
    assert result.status == FetchStatus.FAILED
    assert "HTTP 429" in result.error


@pytest.mark.asyncio
async def test_trends_json_error():
    """TrendsFetcher returns FAILED when _fetch_trends_sync raises a ValueError (JSON decode)."""
    from business_generator.fetchers.trends import TrendsFetcher
    from business_generator.fetchers import FetchResult, FetchStatus

    with patch("asyncio.to_thread", side_effect=ValueError("JSON decode error")):
        fetcher = TrendsFetcher()
        result = await fetcher.fetch("test query")

    assert isinstance(result, FetchResult)
    assert result.status == FetchStatus.FAILED
    assert "JSON decode error" in result.error


@pytest.mark.asyncio
async def test_trends_generic_exception():
    """TrendsFetcher returns FAILED when _fetch_trends_sync raises any generic exception."""
    from business_generator.fetchers.trends import TrendsFetcher
    from business_generator.fetchers import FetchResult, FetchStatus

    with patch("asyncio.to_thread", side_effect=RuntimeError("unknown error")):
        fetcher = TrendsFetcher()
        result = await fetcher.fetch("test query")

    assert isinstance(result, FetchResult)
    assert result.status == FetchStatus.FAILED
    assert "unknown error" in result.error


# ---------------------------------------------------------------------------
# Task 2: Integration test stubs — marked integration + xfail
# ---------------------------------------------------------------------------


@pytest.mark.integration
@pytest.mark.xfail(strict=False, reason="requires live NEWS_API_KEY")
def test_news_integration():
    """Real NewsAPI call — requires NEWS_API_KEY env var."""
    import os
    from business_generator.fetchers.news import NewsFetcher
    from business_generator.fetchers import FetchResult, FetchStatus

    api_key = os.environ.get("NEWS_API_KEY", "")
    if not api_key:
        pytest.skip("NEWS_API_KEY not set")

    fetcher = NewsFetcher(api_key=api_key)
    result = asyncio.get_event_loop().run_until_complete(
        fetcher.fetch("Southeast Asia market expansion")
    )
    assert isinstance(result, FetchResult)
    assert result.status == FetchStatus.SUCCESS
    assert result.items_fetched > 0


@pytest.mark.integration
@pytest.mark.xfail(strict=False, reason="requires local ChromaDB")
def test_ingestion_integration():
    """Market data ingested into market_data ChromaDB collection."""
    from business_generator.fetchers import FetchResult, FetchStatus

    # Stub: actual implementation in plan 04-06
    assert True


# ---------------------------------------------------------------------------
# Plan 04-06: market_ingestion unit tests
# ---------------------------------------------------------------------------


def test_ingest_skips_failed_results(tmp_chroma_client):
    """ingest_fetch_results with FAILED status → chunks_stored=0, collection stays empty."""
    import chromadb
    from business_generator.fetchers import FetchResult, FetchStatus
    from business_generator.fetchers.market_ingestion import ingest_fetch_results

    col = tmp_chroma_client.get_or_create_collection(
        name="market_data_test_failed",
        metadata={"hnsw:space": "cosine"},
    )
    result = FetchResult(
        source="newsapi",
        status=FetchStatus.FAILED,
        documents=["Some article text here."],
        metadatas=[{"source_url": "https://example.com"}],
        items_fetched=0,
        error="API error",
    )
    counts = ingest_fetch_results([result], col)
    assert counts["newsapi"] == 0
    assert col.count() == 0


def test_ingest_stores_chunks(tmp_chroma_client):
    """ingest_fetch_results with SUCCESS status stores at least 1 chunk in collection."""
    from business_generator.fetchers import FetchResult, FetchStatus
    from business_generator.fetchers.market_ingestion import ingest_fetch_results

    col = tmp_chroma_client.get_or_create_collection(
        name="market_data_test_chunks",
        metadata={"hnsw:space": "cosine"},
    )
    long_text = "word " * 100  # 100 words, well over CHUNK_MIN_TOKENS (20)
    result = FetchResult(
        source="newsapi",
        status=FetchStatus.SUCCESS,
        documents=[long_text],
        metadatas=[{"source_url": "https://example.com", "title": "Test", "published_at": "2026-03-15"}],
        items_fetched=1,
    )
    counts = ingest_fetch_results([result], col)
    assert counts["newsapi"] >= 1
    assert col.count() >= 1


def test_ingest_no_none_metadata(tmp_chroma_client):
    """After ingestion, no metadata field should contain a None value."""
    from business_generator.fetchers import FetchResult, FetchStatus
    from business_generator.fetchers.market_ingestion import ingest_fetch_results

    col = tmp_chroma_client.get_or_create_collection(
        name="market_data_test_meta",
        metadata={"hnsw:space": "cosine"},
    )
    long_text = "word " * 100
    result = FetchResult(
        source="rss",
        status=FetchStatus.SUCCESS,
        documents=[long_text],
        metadatas=[{"source_url": "https://example.com/feed", "title": "Feed Item", "published_at": "2026-03-15"}],
        items_fetched=1,
    )
    ingest_fetch_results([result], col)
    stored = col.get(include=["metadatas"])
    for meta in stored["metadatas"]:
        for k, v in meta.items():
            assert v is not None, f"None value found in metadata key: {k}"


def test_ingest_skips_short_text(tmp_chroma_client):
    """Documents with very short text (< CHUNK_MIN_TOKENS) contribute 0 chunks without error."""
    from business_generator.fetchers import FetchResult, FetchStatus
    from business_generator.fetchers.market_ingestion import ingest_fetch_results

    col = tmp_chroma_client.get_or_create_collection(
        name="market_data_test_short",
        metadata={"hnsw:space": "cosine"},
    )
    result = FetchResult(
        source="yfinance",
        status=FetchStatus.SUCCESS,
        documents=["hi"],  # well under 20 tokens
        metadatas=[{"source_url": "", "title": "", "published_at": ""}],
        items_fetched=1,
    )
    counts = ingest_fetch_results([result], col)
    assert counts["yfinance"] == 0
    assert col.count() == 0


def test_source_status_table_all_sources():
    """build_source_status_table with 6 results returns 6 dicts with correct status strings."""
    from business_generator.fetchers import FetchResult, FetchStatus
    from business_generator.fetchers.market_ingestion import build_source_status_table

    sources = ["newsapi", "yfinance", "reddit", "edgar", "rss", "trends"]
    results = [
        FetchResult(source=s, status=FetchStatus.SUCCESS, items_fetched=5)
        for s in sources
    ]
    table = build_source_status_table(results)
    assert len(table) == 6
    for row in table:
        assert "source" in row
        assert "status" in row
        assert "items" in row
        assert "error" in row
        assert row["status"] == "fetched"
        assert row["items"] == 5
        assert row["error"] == ""


def test_source_status_table_missing_source():
    """If 'trends' not in results, table entry for 'trends' has status='skipped'."""
    from business_generator.fetchers import FetchResult, FetchStatus
    from business_generator.fetchers.market_ingestion import build_source_status_table

    sources = ["newsapi", "yfinance", "reddit", "edgar", "rss"]  # no "trends"
    results = [
        FetchResult(source=s, status=FetchStatus.SUCCESS, items_fetched=3)
        for s in sources
    ]
    table = build_source_status_table(results)
    assert len(table) == 6
    trends_row = next(r for r in table if r["source"] == "trends")
    assert trends_row["status"] == "skipped"


@pytest.mark.integration
def test_ingestion_pipeline_integration(tmp_chroma_client):
    """Integration: 6 FetchResults (all SUCCESS) → data lands in market_data collection."""
    from business_generator.fetchers import FetchResult, FetchStatus
    from business_generator.fetchers.market_ingestion import ingest_fetch_results
    from business_generator.ingestion.store import get_or_create_market_data_collection

    col = get_or_create_market_data_collection(tmp_chroma_client)
    assert col.metadata.get("hnsw:space") == "cosine"

    sources = ["newsapi", "yfinance", "reddit", "edgar", "rss", "trends"]
    doc_text = "Market data text. " * 50  # ~150 tokens — fits in one chunk
    results = [
        FetchResult(
            source=s,
            status=FetchStatus.SUCCESS,
            documents=[doc_text],
            metadatas=[{"source_url": "", "title": s + " item", "published_at": "2026-03-15"}],
            items_fetched=1,
        )
        for s in sources
    ]
    counts = ingest_fetch_results(results, col)
    # Each document should produce at least 1 chunk
    assert col.count() >= 6
    # All sources should have been processed
    assert set(counts.keys()) == set(sources)
    for s in sources:
        assert counts[s] >= 1
