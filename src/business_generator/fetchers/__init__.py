"""Market data fetchers package.

Exports the shared data contracts, cache, and orchestrator.
Source-specific fetchers live in their own modules (news.py, stock.py, etc.)
and are imported directly by callers.
"""
from .base import BaseFetcher, FetchResult, FetchStatus
from .cache import FetchCache, CACHE_TTL_SECONDS
from .news import NewsFetcher
from .orchestrator import fetch_all, DEFAULT_TIMEOUTS
from .rss import RSSFetcher

__all__ = [
    "BaseFetcher",
    "FetchResult",
    "FetchStatus",
    "FetchCache",
    "CACHE_TTL_SECONDS",
    "fetch_all",
    "DEFAULT_TIMEOUTS",
    "NewsFetcher",
    "RSSFetcher",
]
