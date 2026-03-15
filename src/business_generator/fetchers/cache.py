"""SQLite response cache for market data fetchers with per-source TTL."""
from __future__ import annotations

import dataclasses
import json
import time
from pathlib import Path
from typing import TYPE_CHECKING

import aiosqlite

if TYPE_CHECKING:
    from .base import FetchResult

# Hard-coded TTLs per CONTEXT.md locked decisions — not configurable in config.json
CACHE_TTL_SECONDS: dict[str, int] = {
    "newsapi":  6 * 3600,       # 6 hours
    "yfinance": 1 * 3600,       # 1 hour
    "reddit":   3 * 3600,       # 3 hours
    "edgar":    7 * 24 * 3600,  # 7 days (quarterly cadence)
    "trends":   12 * 3600,      # 12 hours
    "rss":      3 * 3600,       # 3 hours
}

_CREATE_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS fetch_cache (
    source      TEXT NOT NULL,
    cache_key   TEXT NOT NULL,
    fetched_at  REAL NOT NULL,
    payload     TEXT NOT NULL,
    PRIMARY KEY (source, cache_key)
)
"""


class FetchCache:
    """Async SQLite cache for fetcher responses.

    Usage:
        cache = FetchCache(CACHE_DB_PATH)
        await cache.initialize()

        hit = await cache.get("newsapi", cache_key, ttl_seconds=CACHE_TTL_SECONDS["newsapi"])
        if hit is None:
            result = await fetcher.fetch(query)
            await cache.set("newsapi", cache_key, result)
    """

    def __init__(self, db_path: str | Path) -> None:
        self.db_path = str(db_path)

    async def initialize(self) -> None:
        """Create the fetch_cache table if it does not exist."""
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(_CREATE_TABLE_SQL)
            await db.commit()

    async def get(self, source: str, cache_key: str, ttl_seconds: int) -> dict | None:
        """Return cached payload dict if present and within TTL, else None."""
        async with aiosqlite.connect(self.db_path) as db:
            async with db.execute(
                "SELECT payload, fetched_at FROM fetch_cache WHERE source=? AND cache_key=?",
                (source, cache_key),
            ) as cursor:
                row = await cursor.fetchone()

        if row is None:
            return None

        payload_json, fetched_at = row
        if time.time() - fetched_at > ttl_seconds:
            return None  # expired

        return json.loads(payload_json)

    async def set(self, source: str, cache_key: str, result: "FetchResult") -> None:
        """Store a FetchResult payload as JSON in the cache table.

        Callers pass pre-built cache_key (e.g., f"{query}:{date_str}").
        FetchStatus enum is serialized to its string value so JSON can encode it.
        """
        raw = dataclasses.asdict(result)
        # asdict() preserves the Enum object — convert to plain string value for JSON
        raw["status"] = result.status.value
        payload = json.dumps(raw)
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                """
                INSERT OR REPLACE INTO fetch_cache (source, cache_key, fetched_at, payload)
                VALUES (?, ?, ?, ?)
                """,
                (source, cache_key, time.time(), payload),
            )
            await db.commit()
