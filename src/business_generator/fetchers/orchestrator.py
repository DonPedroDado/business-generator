"""fetch_all() — parallel orchestrator with per-source timeouts and optional cache."""
from __future__ import annotations

import asyncio
from typing import TYPE_CHECKING

from .base import BaseFetcher, FetchResult, FetchStatus

if TYPE_CHECKING:
    from .cache import FetchCache

# Per-source timeout defaults (seconds) — Claude's discretion per CONTEXT.md
DEFAULT_TIMEOUTS: dict[str, float] = {
    "newsapi":  15.0,
    "yfinance": 10.0,
    "reddit":   20.0,
    "edgar":    30.0,
    "rss":      15.0,
    "trends":   20.0,
}


async def fetch_all(
    query: str,
    fetchers: list[BaseFetcher],
    timeouts: dict[str, float] | None = None,
    force_refresh: bool = False,
    cache: "FetchCache | None" = None,
) -> list[FetchResult]:
    """Run all fetchers in full parallel with per-source timeouts.

    Each fetcher is wrapped in _guarded() which:
    - Checks cache first (if cache provided and not force_refresh)
    - Wraps fetch() in asyncio.wait_for with per-source timeout
    - Returns FetchResult(FAILED) on TimeoutError or any other exception

    Raises RuntimeError if ALL sources return FAILED — zero successful sources
    means analysis cannot proceed.
    """
    effective_timeouts = {**DEFAULT_TIMEOUTS, **(timeouts or {})}

    async def _guarded(fetcher: BaseFetcher) -> FetchResult:
        source = fetcher.source_name
        timeout = effective_timeouts.get(source, 30.0)

        # Cache lookup before network call
        if cache is not None and not force_refresh:
            from .cache import CACHE_TTL_SECONDS
            ttl = CACHE_TTL_SECONDS.get(source, 3600)
            try:
                cached = await cache.get(source, query, ttl_seconds=ttl)
                if cached is not None:
                    # Reconstruct FetchResult from cached dict
                    status = FetchStatus(cached["status"])
                    return FetchResult(
                        source=cached["source"],
                        status=status,
                        documents=cached.get("documents", []),
                        metadatas=cached.get("metadatas", []),
                        error=cached.get("error"),
                        items_fetched=cached.get("items_fetched", 0),
                    )
            except Exception:
                pass  # cache errors are non-fatal — fall through to live fetch

        # Live fetch with timeout
        try:
            return await asyncio.wait_for(fetcher.fetch(query), timeout=timeout)
        except asyncio.TimeoutError:
            return FetchResult(source=source, status=FetchStatus.FAILED, error="timeout")
        except Exception as exc:
            return FetchResult(source=source, status=FetchStatus.FAILED, error=str(exc))

    results: list[FetchResult] = list(
        await asyncio.gather(*[_guarded(f) for f in fetchers])
    )

    # Abort check: if all results are FAILED, analysis cannot proceed
    if results and all(r.status == FetchStatus.FAILED for r in results):
        raise RuntimeError("All sources failed — cannot proceed with analysis")

    return results
