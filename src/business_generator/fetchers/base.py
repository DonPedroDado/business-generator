"""Fetcher data contracts: FetchStatus enum, FetchResult dataclass, BaseFetcher base class."""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Optional


class FetchStatus(Enum):
    SUCCESS = "success"
    PARTIAL = "partial"    # some results returned but errors occurred
    FAILED = "failed"      # no results; source unavailable or errored
    SKIPPED = "skipped"    # explicitly skipped (e.g., no API key configured)


@dataclass
class FetchResult:
    source: str                               # e.g. "newsapi", "yfinance", "reddit"
    status: FetchStatus
    documents: list[str] = field(default_factory=list)    # raw text chunks pre-ingestion
    metadatas: list[dict] = field(default_factory=list)   # parallel to documents
    error: Optional[str] = None               # human-readable; set on FAILED only
    items_fetched: int = 0


class BaseFetcher:
    """Base class for all market data fetchers.

    Subclasses must override fetch() and set source_name as a class variable.
    Not an ABC — plain class with NotImplementedError avoids __init_subclass__
    registration issues.
    """

    source_name: str = ""

    async def fetch(self, query: str) -> FetchResult:
        raise NotImplementedError(
            f"{type(self).__name__} must implement fetch(query: str) -> FetchResult"
        )
