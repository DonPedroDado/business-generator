"""Market data fetchers package.

Exports the shared data contracts, cache, and orchestrator.
Source-specific fetchers live in their own modules (news.py, stock.py, etc.)
and are imported directly by callers.
"""
from .base import BaseFetcher, FetchResult, FetchStatus
from .cache import FetchCache, CACHE_TTL_SECONDS
from .edgar import EdgarFetcher
from .market_ingestion import ingest_fetch_results, build_source_status_table
from .news import NewsFetcher
from .orchestrator import fetch_all, DEFAULT_TIMEOUTS
from .reddit import RedditFetcher, REDDIT_SUBREDDITS
from .rss import RSSFetcher
from .stock import StockFetcher
from .trends import TrendsFetcher

__all__ = [
    "BaseFetcher",
    "FetchResult",
    "FetchStatus",
    "FetchCache",
    "CACHE_TTL_SECONDS",
    "fetch_all",
    "DEFAULT_TIMEOUTS",
    "ingest_fetch_results",
    "build_source_status_table",
    "EdgarFetcher",
    "NewsFetcher",
    "RedditFetcher",
    "REDDIT_SUBREDDITS",
    "RSSFetcher",
    "StockFetcher",
    "TrendsFetcher",
]
