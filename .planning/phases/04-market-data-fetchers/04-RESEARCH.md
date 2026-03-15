# Phase 4: Market Data Fetchers - Research

**Researched:** 2026-03-15
**Domain:** Async data fetching — NewsAPI, yfinance, asyncpraw, edgartools, feedparser, trendspyg, SQLite caching
**Confidence:** HIGH (core libraries verified via PyPI and official docs; degradation patterns MEDIUM)

---

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions

**Query derivation**
- A lightweight LLM call extracts 2-3 search terms from the user's strategic question before fetching starts — silently, no user review gate before fetching begins
- The same 2-3 terms are reused across NewsAPI, Reddit, and Google Trends (no per-fetcher term variation)
- All fetchers collect data about the market to answer the user's question — not about the user's own company. "Should we expand into Southeast Asia?" → fetchers pull market data about Southeast Asian markets, not the user's internal business
- For SEC EDGAR and yfinance: LLM separately extracts relevant publicly traded companies/tickers from the question context (e.g., major players in the target market), not the user's own company

**Companies-per-query scope**
- The number of companies targeted for SEC and yfinance is user-configurable
- Dashboard users: shown as a field on the analysis form alongside the question input (per-analysis control)
- SDK/programmatic users: set via `data/config.json` (e.g., `"max_companies": 3`), default 3
- SEC filing types: 10-K and 10-Q only — 8-K (material event disclosures) excluded in v1

**Cache freshness policy — hard-coded TTLs (not configurable)**
- News (NewsAPI): 6 hours
- Stock prices (yfinance): 1 hour
- Reddit (asyncpraw): 3 hours
- SEC filings (edgartools): 7 days
- Google Trends (trendspyg): 12 hours
- RSS feeds (feedparser): 3 hours
- Cache key: `query + date`
- `force_refresh` flag bypasses cache: `Analyzer(force_refresh=True)` for SDK; checkbox for dashboard

**Graceful degradation**
- Analysis always proceeds on whatever data was successfully fetched — the only hard block is zero sources returning data
- Source-status table appears in every report header: each source shows fetched / failed / skipped with a one-line failure reason — always visible, not buried in logs
- All 6 sources fetched in full parallel with per-source timeouts — a slow or failing source does not block others

### Claude's Discretion
- Per-source timeout values (e.g., 10s for stock data, 30s for SEC scraping)
- LLM prompt used for keyword and company extraction from the user's question
- SQLite schema for the response cache (table structure, indexing strategy)
- How asyncpraw is wired into the FastAPI backend event loop (validated concern from STATE.md — do not use in Streamlit process)
- trendspyg failure mode handling (429, API instability) — must not block other fetchers
- Reddit subreddit selection strategy (query-based subreddit search vs. fixed list vs. user-configurable)
- How extracted companies are deduped across LLM extractions for the same question

### Deferred Ideas (OUT OF SCOPE)
- Per-source TTL configurability in config.json — v2 candidate
- 8-K material event disclosures (SEC) — v2 candidate
- Priority-tiered parallel fetching (fast sources first) — v2 optimization; full parallel is sufficient for v1
- User-editable company list for SEC/yfinance before fetch — v2 candidate
- Reddit subreddit configuration by user — deferred; Claude decides subreddit selection strategy in v1
</user_constraints>

---

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|-----------------|
| SIGNAL-01 | Tool fetches news articles via NewsAPI for queries relevant to the user's question | newsapi-python 0.2.7 sync client; wrap with asyncio.to_thread; 100 req/day free tier constraint documented |
| SIGNAL-02 | Tool fetches stock price and financial data via yfinance (no API key required) | yfinance 1.2.0 with yf.download() for multi-ticker; wrap sync calls with asyncio.to_thread |
| SIGNAL-03 | Tool fetches Reddit discussions and sentiment via asyncpraw — runs inside FastAPI backend | asyncpraw 7.8.1 native async; wired via FastAPI lifespan context manager, not Streamlit |
| SIGNAL-04 | Tool fetches SEC filings (10-K, 10-Q) via edgartools and indexes extracted text | edgartools 5.23.2; requires EDGAR_IDENTITY env var; 9 req/sec default; wrap sync with executor |
| SIGNAL-05 | Tool fetches content from user-provided RSS feed URLs via feedparser | feedparser 6.0.10 sync; fetch URL with httpx async then parse; no native async |
| SIGNAL-06 | Tool fetches Google Trends data via trendspyg with graceful degradation | trendspyg 0.4.2; wrap in try/except with asyncio.wait_for timeout; degrade gracefully on any exception |
</phase_requirements>

---

## Summary

Phase 4 builds six async data fetchers, a SQLite response cache, and a market ingestion pipeline that routes all fetcher output through the existing Phase 1 chunker and into a new `market_data` ChromaDB collection. The six libraries span a spectrum from natively async (asyncpraw) to strictly synchronous (newsapi-python, yfinance, edgartools, feedparser), requiring a consistent pattern for wrapping sync libraries with `asyncio.to_thread()` so they do not block the FastAPI event loop.

The most structurally significant decision is that all 6 fetchers run in full parallel with per-source timeouts using `asyncio.gather(return_exceptions=True)`. Every fetcher returns a `FetchResult` dataclass with a structured `SourceStatus` — no fetcher can raise an unhandled exception to the orchestrator. The source-status table is populated regardless of outcome. The only abort condition is zero successful sources.

The two highest-risk integrations require special handling: asyncpraw must be initialized inside the FastAPI `lifespan` context manager (never from Streamlit), and trendspyg is a community-maintained replacement for the archived pytrends and must be isolated with aggressive per-call timeouts and fallback to `SourceStatus.FAILED` on any exception.

**Primary recommendation:** Build a thin `BaseFetcher` ABC with a single `async def fetch(query: str) -> FetchResult` contract. Sync libraries (newsapi, yfinance, edgartools, feedparser) wrap their blocking calls with `asyncio.to_thread()`. All six fetcher instances are invoked together via `asyncio.gather()` with `asyncio.wait_for()` per-fetcher timeouts. The SQLite cache sits as middleware called before the actual fetch.

---

## Standard Stack

### Core

| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| newsapi-python | 0.2.7 | NewsAPI.org client — `/everything` endpoint for article search | Official client; synchronous; free tier 100 req/day |
| yfinance | 1.2.0 | Yahoo Finance — stock prices, fundamentals, no API key | Standard open-source finance data; no key required |
| asyncpraw | 7.8.1 | Reddit API — async, no manual sleep calls needed, Production/Stable | Only async Reddit client for Python; handles rate limiting internally |
| edgartools | 5.23.2 | SEC EDGAR — 10-K/10-Q text and XBRL financial data | Most feature-complete EDGAR library; structured Python objects |
| feedparser | 6.0.10 | RSS/Atom feed parsing | Battle-tested 15+ year standard for feed parsing in Python |
| trendspyg | 0.4.2 | Google Trends data — replacement for archived pytrends | Only maintained pytrends successor as of pytrends archive (April 2025) |
| aiosqlite | latest | Async SQLite for response cache | Async bridge to stdlib sqlite3; non-blocking in asyncio context |

### Supporting

| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| httpx | (already in pyproject.toml) | Async HTTP for RSS URL fetching before feedparser parses | feedparser has no native async HTTP; use httpx to fetch, feedparser to parse |
| asyncio.to_thread | stdlib (Python 3.9+) | Wrap sync library calls to run in thread pool | Use for newsapi, yfinance, edgartools, feedparser blocking calls |
| asyncio.wait_for | stdlib | Per-task timeout wrapper | Wrap each fetcher coroutine before gather — enables per-source timeouts |

### Alternatives Considered

| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| trendspyg | pytrends | pytrends archived April 2025; trendspyg is the only maintained successor |
| trendspyg | pytrends-modern | pytrends-modern 0.2.5 combines pytrends + trendspyg; less tested, CONTEXT.md mandates trendspyg |
| aiosqlite | stdlib sqlite3 + thread | aiosqlite is the standard async bridge; less boilerplate than manual threading |
| asyncio.to_thread | loop.run_in_executor | asyncio.to_thread is the modern 3.9+ idiom; same semantics, cleaner syntax |

**Installation (additions to pyproject.toml):**
```bash
pip install newsapi-python asyncpraw edgartools feedparser trendspyg aiosqlite
# httpx already present; yfinance already present if added by user; add to pyproject.toml
```

---

## Architecture Patterns

### Recommended Project Structure

```
src/business_generator/
├── fetchers/
│   ├── __init__.py           # exports FetchResult, FetchStatus, SourceStatus
│   ├── base.py               # BaseFetcher ABC, FetchResult, FetchStatus, SourceStatus
│   ├── cache.py              # SQLite response cache — get/set with TTL per source
│   ├── orchestrator.py       # fetch_all() — asyncio.gather over all 6 fetchers
│   ├── keyword_extractor.py  # LLM call: extract 2-3 search terms + tickers from question
│   ├── news.py               # NewsFetcher (newsapi-python)
│   ├── stock.py              # StockFetcher (yfinance)
│   ├── reddit.py             # RedditFetcher (asyncpraw)
│   ├── edgar.py              # EdgarFetcher (edgartools)
│   ├── rss.py                # RSSFetcher (feedparser + httpx)
│   └── trends.py             # TrendsFetcher (trendspyg)
├── ingestion/
│   ├── store.py              # ADD: get_or_create_market_data_collection()
│   └── ...                   # existing Phase 1 modules unchanged
└── config.py                 # ADD: CACHE_DB_PATH constant
```

### Pattern 1: BaseFetcher ABC with Structured Result

**What:** Every fetcher implements a single `async def fetch(query: str) -> FetchResult` method. No fetcher can raise — exceptions are caught internally and returned as `FetchStatus.FAILED`.
**When to use:** All 6 fetchers follow this contract without exception.

```python
# src/business_generator/fetchers/base.py
from __future__ import annotations
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional


class FetchStatus(Enum):
    SUCCESS = "success"
    PARTIAL = "partial"   # some results returned but errors occurred
    FAILED = "failed"     # no results; source unavailable or errored
    SKIPPED = "skipped"   # explicitly skipped (e.g., no API key configured)


@dataclass
class FetchResult:
    source: str                   # e.g. "newsapi", "yfinance", "reddit"
    status: FetchStatus
    documents: list[str] = field(default_factory=list)   # raw text chunks pre-ingestion
    metadatas: list[dict] = field(default_factory=list)  # parallel to documents
    error: Optional[str] = None   # human-readable; set on FAILED only
    items_fetched: int = 0


class BaseFetcher:
    source_name: str = ""

    async def fetch(self, query: str) -> FetchResult:
        raise NotImplementedError
```

### Pattern 2: Sync-to-Async Wrapping with asyncio.to_thread

**What:** Sync libraries (newsapi, yfinance, edgartools, feedparser) are called inside `asyncio.to_thread()` so they do not block the event loop.
**When to use:** Any library that does not have native async support.

```python
# Example: NewsFetcher
import asyncio
from newsapi import NewsApiClient

class NewsFetcher(BaseFetcher):
    source_name = "newsapi"

    def __init__(self, api_key: str):
        self._client = NewsApiClient(api_key=api_key)

    async def fetch(self, query: str) -> FetchResult:
        try:
            result = await asyncio.to_thread(
                self._client.get_everything,
                q=query,
                language="en",
                sort_by="relevancy",
                page_size=20,
            )
            # extract and return articles
        except Exception as exc:
            return FetchResult(source=self.source_name, status=FetchStatus.FAILED, error=str(exc))
```

### Pattern 3: Per-Source Timeout via asyncio.wait_for

**What:** Each fetcher coroutine is wrapped in `asyncio.wait_for(timeout=N)` before being passed to `asyncio.gather(return_exceptions=True)`. A timeout counts as FAILED for that source only.
**When to use:** Always — in the orchestrator's `fetch_all()` function.

```python
# src/business_generator/fetchers/orchestrator.py
import asyncio

async def fetch_all(query: str, fetchers: list[BaseFetcher], timeouts: dict[str, float]) -> list[FetchResult]:
    """Run all fetchers in parallel; per-source timeouts; never raises."""
    async def _guarded(fetcher: BaseFetcher) -> FetchResult:
        timeout = timeouts.get(fetcher.source_name, 30.0)
        try:
            return await asyncio.wait_for(fetcher.fetch(query), timeout=timeout)
        except asyncio.TimeoutError:
            return FetchResult(source=fetcher.source_name, status=FetchStatus.FAILED, error="timeout")
        except Exception as exc:
            return FetchResult(source=fetcher.source_name, status=FetchStatus.FAILED, error=str(exc))

    results = await asyncio.gather(*[_guarded(f) for f in fetchers])
    return list(results)
```

### Pattern 4: asyncpraw in FastAPI Lifespan

**What:** asyncpraw Reddit instance is created once in the FastAPI lifespan context manager and attached to `app.state`. Route handlers and background tasks access it from `app.state.reddit`.
**When to use:** Only in the FastAPI backend. Never in Streamlit process.

```python
# In FastAPI app startup (Phase 7 will wire the UI; Phase 4 builds the fetcher only)
from contextlib import asynccontextmanager
import asyncpraw

@asynccontextmanager
async def lifespan(app: FastAPI):
    async with asyncpraw.Reddit(
        client_id=os.environ["REDDIT_CLIENT_ID"],
        client_secret=os.environ["REDDIT_CLIENT_SECRET"],
        user_agent="MarketTrendAnalyzer/1.0",
    ) as reddit:
        app.state.reddit = reddit
        yield
    # reddit.close() called automatically by async context manager on exit
```

### Pattern 5: SQLite Response Cache with Per-Source TTL

**What:** A single SQLite table keyed by `(source, query, date_bucket)` stores raw fetch results as JSON. Lookups happen before any network call. TTLs are hard-coded per source in a constant dict.
**When to use:** Every fetcher call passes through cache before hitting the network.

```python
# src/business_generator/fetchers/cache.py
# Schema:
# CREATE TABLE IF NOT EXISTS fetch_cache (
#     source TEXT NOT NULL,
#     cache_key TEXT NOT NULL,
#     fetched_at REAL NOT NULL,    -- unix timestamp
#     payload TEXT NOT NULL,        -- JSON serialized FetchResult
#     PRIMARY KEY (source, cache_key)
# )

# TTL map (seconds) — hard-coded per CONTEXT.md locked decisions
CACHE_TTL_SECONDS: dict[str, int] = {
    "newsapi":  6 * 3600,
    "yfinance": 1 * 3600,
    "reddit":   3 * 3600,
    "edgar":    7 * 24 * 3600,
    "trends":   12 * 3600,
    "rss":      3 * 3600,
}
```

### Pattern 6: edgartools Identity and Filing Text Extraction

**What:** edgartools requires `EDGAR_IDENTITY` env var (name + email) to satisfy SEC User-Agent requirement. Use `Company(ticker).get_filings(form="10-K").latest()` then access `.obj()` for text content.

```python
# SEC requires identity header — must be set before any edgar call
import os
from edgar import Company, set_identity

# Set once at app startup — reads from env var
edgar_identity = os.environ.get("EDGAR_IDENTITY", "")
if edgar_identity:
    set_identity(edgar_identity)

# Blocking call — wrap in asyncio.to_thread
def _fetch_filings_sync(ticker: str, form: str, max_count: int) -> list[str]:
    company = Company(ticker)
    filings = company.get_filings(form=form).latest(max_count)
    texts = []
    for filing in filings:
        obj = filing.obj()
        if hasattr(obj, "text"):
            texts.append(obj.text)
    return texts
```

### Anti-Patterns to Avoid

- **Calling asyncpraw from Streamlit process:** Streamlit manages its own event loop; asyncpraw in Streamlit will raise `RuntimeError: This event loop is already running`. Always call the reddit fetcher from the FastAPI backend only.
- **Using asyncio.gather without return_exceptions=True:** A single source failure will cancel all other in-flight fetches. Always use `return_exceptions=True` or wrap each coro in `_guarded()` as shown above.
- **Calling trendspyg without a timeout:** Google Trends can hang indefinitely on slow responses. Always wrap in `asyncio.wait_for`.
- **Storing None in ChromaDB metadata:** Established pitfall from Phase 1 — all metadata values must be str/int/float/bool. Fetcher metadatas must default `source_url` to `""` not `None`.
- **Creating tiktoken encoder inside fetch loop:** Phase 1 decision — initialize at module level. Market ingestion pipeline calls the same chunker; no second encoder needed.
- **Using edgartools without set_identity:** SEC EDGAR refuses requests without a User-Agent identity. The fetch will silently return 403 or raise. Always set EDGAR_IDENTITY before first edgar call.

---

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Rate limiting for asyncpraw | Custom sleep/retry loop | asyncpraw internal rate limiting | asyncpraw handles Reddit API rate limits automatically — no sleep calls needed |
| RSS feed parsing | Custom XML parser | feedparser | Handles 20+ feed format variants, encoding detection, malformed XML tolerance |
| SEC filing structure parsing | Custom HTML scraper | edgartools | 10-K/10-Q structure varies by filer; edgartools handles item section extraction |
| News article deduplication | Custom hash comparison | newsapi-python article IDs | NewsAPI returns article IDs; use as doc_id to prevent duplicate ingestion |
| Async SQLite | sqlite3 + manual thread | aiosqlite | aiosqlite uses a shared thread per connection with a request queue — safe and non-blocking |
| trendspyg retry logic | Custom retry with backoff | Wrap in try/except + `asyncio.wait_for` | trendspyg has built-in 5-minute TTL cache; retry not warranted given graceful-degradation design |

**Key insight:** The fetcher layer is orchestration, not transformation. The hard problems (feed parsing, EDGAR structure, rate limiting) are solved by the dedicated libraries. Phase 4 code wires them together with consistent error handling, caching, and result types.

---

## Common Pitfalls

### Pitfall 1: asyncpraw Event Loop Conflict with Streamlit
**What goes wrong:** Calling `await reddit.subreddit(...)` from a Streamlit callback raises `RuntimeError: This event loop is already running` because Streamlit runs its own event loop.
**Why it happens:** asyncpraw is async-native; Streamlit's event loop blocks a second loop from starting.
**How to avoid:** Reddit fetcher lives in FastAPI backend only. Phase 4 builds the fetcher class; Phase 7 (dashboard) will add a FastAPI endpoint that calls it. Streamlit calls the FastAPI endpoint via HTTP, never asyncpraw directly.
**Warning signs:** Any import of asyncpraw inside a Streamlit `st.*` callback or `@st.cache_data` function.

### Pitfall 2: trendspyg Instability and Hang
**What goes wrong:** trendspyg calls can hang indefinitely or raise undocumented exceptions when Google Trends rate-limits or changes its response format.
**Why it happens:** trendspyg is a community library wrapping an unofficial/alpha Google API (launched July 2025). It has built-in 5-minute cache but no documented retry or timeout behavior.
**How to avoid:** Always wrap `TrendsFetcher.fetch()` in `asyncio.wait_for(timeout=20.0)`. Catch all exceptions (not just `asyncio.TimeoutError`). Return `FetchStatus.FAILED` with the exception message as the error string. The orchestrator continues with other 5 sources.
**Warning signs:** Test hangs that never terminate; intermittent `HTTPError` or `JSONDecodeError` in CI.

### Pitfall 3: edgartools Missing EDGAR_IDENTITY
**What goes wrong:** All edgartools calls return 403 responses or raise `httpx.HTTPStatusError` if the User-Agent header is not set.
**Why it happens:** SEC requires applications to identify themselves via User-Agent (`Name email@example.com` format). edgartools enforces this via `set_identity()` which sets the `EDGAR_IDENTITY` env var.
**How to avoid:** Add `EDGAR_IDENTITY` to the project's required env var list. Call `set_identity(os.environ["EDGAR_IDENTITY"])` at application startup before any edgar call. Document in README that this is a required one-time setup step.
**Warning signs:** `403 Forbidden` errors from EDGAR during fetcher tests.

### Pitfall 4: newsapi-python Free Tier (100 req/day)
**What goes wrong:** NewsAPI's free developer tier is limited to 100 requests per day and cannot be used in production/staging. Heavy test runs burn through the daily quota.
**Why it happens:** NewsAPI.org enforces per-API-key request quotas.
**How to avoid:** In unit tests, mock `NewsApiClient.get_everything`. Use the real API key only in integration tests marked `@pytest.mark.integration`. Cache responses aggressively (6-hour TTL already locked). Skip if `NEWS_API_KEY` env var is absent.
**Warning signs:** `429 Too Many Requests` responses; test suite consuming the day's quota.

### Pitfall 5: SQLite Cache Not Thread-Safe with asyncio
**What goes wrong:** Using the standard `sqlite3` module directly from async code with a module-level connection causes `ProgrammingError: SQLite objects created in a thread can only be used in that same thread`.
**Why it happens:** sqlite3 connections are not thread-safe across threads, and asyncio may resume coroutines on different threads.
**How to avoid:** Use `aiosqlite` which maintains a dedicated thread per connection and routes all operations through a request queue. Never share a raw sqlite3 connection across `await` boundaries.
**Warning signs:** `sqlite3.ProgrammingError` in production or intermittent test failures.

### Pitfall 6: yfinance Thread Safety
**What goes wrong:** Concurrent `yfinance.download()` calls with the same ticker and different parameters can overwrite each other's results (known issue: yfinance#2557).
**Why it happens:** yfinance uses module-level state for some operations.
**How to avoid:** Fetch each ticker separately with `asyncio.to_thread(yf.Ticker(ticker).history, ...)` rather than `yf.download([list])`. One `asyncio.to_thread` call per ticker, then `asyncio.gather` them. This is safe because each call gets its own `Ticker` object.
**Warning signs:** Inconsistent or swapped financial data when multiple tickers fetched concurrently.

---

## Code Examples

### Fetching latest 10-K filing text with edgartools (sync, wrap with asyncio.to_thread)

```python
# Source: edgartools official docs + PyPI v5.23.2
from edgar import Company, set_identity
import asyncio

def _get_filing_text_sync(ticker: str) -> list[str]:
    """Synchronous — call via asyncio.to_thread."""
    company = Company(ticker)
    filing = company.get_filings(form="10-K").latest(1)
    if not filing:
        return []
    obj = filing.obj()
    # filing.obj() returns a TenK object; .text gives the full document text
    text = getattr(obj, "text", "") or ""
    return [text] if text else []

async def fetch_edgar_text(ticker: str) -> list[str]:
    return await asyncio.to_thread(_get_filing_text_sync, ticker)
```

### asyncpraw subreddit search (async native)

```python
# Source: asyncpraw readthedocs v7.8.1
import asyncpraw

async def search_reddit(reddit: asyncpraw.Reddit, query: str, limit: int = 25) -> list[dict]:
    """reddit instance provided by FastAPI app.state.reddit (lifespan-managed)."""
    results = []
    subreddit = await reddit.subreddit("investing+stocks+business+economics")
    async for post in subreddit.search(query, sort="relevance", limit=limit):
        results.append({
            "title": post.title,
            "selftext": post.selftext,
            "score": post.score,
            "url": post.url,
        })
    return results
```

### feedparser RSS with async HTTP fetch

```python
# feedparser has no native async; fetch URL with httpx then parse
# Source: feedparser 6.0.10 docs + httpx (already in pyproject.toml)
import feedparser
import httpx
import asyncio

async def fetch_rss(url: str, timeout: float = 15.0) -> list[dict]:
    async with httpx.AsyncClient(timeout=timeout) as client:
        response = await client.get(url)
        response.raise_for_status()
    feed = await asyncio.to_thread(feedparser.parse, response.text)
    return [
        {"title": e.get("title", ""), "summary": e.get("summary", ""), "link": e.get("link", "")}
        for e in feed.entries
    ]
```

### trendspyg with timeout and graceful degradation

```python
# Source: trendspyg 0.4.2 PyPI + GitHub flack0x/trendspyg
import asyncio
import trendspyg  # usage TBD based on library API; wrap entire call defensively

async def fetch_trends(query: str, timeout: float = 20.0) -> FetchResult:
    try:
        raw = await asyncio.wait_for(
            asyncio.to_thread(_fetch_trends_sync, query),
            timeout=timeout,
        )
        return FetchResult(source="trends", status=FetchStatus.SUCCESS, documents=raw)
    except asyncio.TimeoutError:
        return FetchResult(source="trends", status=FetchStatus.FAILED, error="timeout after 20s")
    except Exception as exc:
        return FetchResult(source="trends", status=FetchStatus.FAILED, error=str(exc))
```

### aiosqlite cache with TTL check

```python
# Source: aiosqlite docs + pattern
import aiosqlite
import time
import json

async def cache_get(db_path: str, source: str, cache_key: str, ttl_seconds: int) -> dict | None:
    async with aiosqlite.connect(db_path) as db:
        async with db.execute(
            "SELECT payload, fetched_at FROM fetch_cache WHERE source=? AND cache_key=?",
            (source, cache_key),
        ) as cursor:
            row = await cursor.fetchone()
    if row is None:
        return None
    payload, fetched_at = row
    if time.time() - fetched_at > ttl_seconds:
        return None   # expired
    return json.loads(payload)
```

---

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| pytrends for Google Trends | trendspyg | April 2025 (pytrends archived) | pytrends is dead; trendspyg is the only maintained successor |
| `@app.on_event("startup")` FastAPI | `lifespan` context manager | FastAPI 0.93+ | `on_event` deprecated; lifespan is the correct pattern for managing asyncpraw session |
| `loop.run_in_executor(None, fn)` | `asyncio.to_thread(fn)` | Python 3.9 | to_thread is cleaner idiom; same semantics, no need to get event loop manually |

**Deprecated/outdated:**
- `pytrends`: Archived April 2025 — do not use
- `@app.on_event("startup"/"shutdown")` in FastAPI: Deprecated in favor of `lifespan` context manager
- `asyncio.get_event_loop().run_in_executor()`: Replaced by `asyncio.to_thread()` in Python 3.9+

---

## Open Questions

1. **trendspyg exact API surface**
   - What we know: trendspyg 0.4.2 exists, has built-in 5-min cache, supports trending searches and related queries. CSV export requires Chrome.
   - What's unclear: Whether the primary fetch interface is `TrendReq`, a function, or a class; exact exception types raised on 429/timeout.
   - Recommendation: In plan 04-05, read trendspyg source directly before writing the fetcher. The library is small (~400 lines). Treat as LOW confidence until verified against source.

2. **edgartools text extraction method for 10-K narrative sections**
   - What we know: `filing.obj()` returns a typed object (e.g., `TenK`). XBRL-based financial statement extraction is well-documented. Full narrative text access is less documented.
   - What's unclear: Whether `.text` or `.items` or another accessor reliably returns the MD&A and risk factor sections as plain text suitable for chunking.
   - Recommendation: In plan 04-03, test `TenK.items` accessor (edgartools uses item-level section extraction for 10-K) and `TenK.text`. Confirm which returns chunker-friendly plaintext.

3. **Reddit subreddit selection strategy**
   - What we know: asyncpraw supports `reddit.subreddits.search(query)` for dynamic discovery and `reddit.subreddit("name+name2")` for multi-subreddit queries.
   - What's unclear: Whether dynamic subreddit search via `subreddits.search()` returns reliably relevant communities for business/market queries.
   - Recommendation: Default to a fixed multi-subreddit string like `"investing+stocks+business+economics+financialindependence"` for v1. This is Claude's discretion per CONTEXT.md.

---

## Validation Architecture

### Test Framework

| Property | Value |
|----------|-------|
| Framework | pytest + pytest-asyncio (asyncio_mode = "auto") |
| Config file | `pyproject.toml` — `[tool.pytest.ini_options]` |
| Quick run command | `pytest tests/test_fetchers.py -x -q` |
| Full suite command | `pytest tests/ -q` |

### Phase Requirements → Test Map

| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| SIGNAL-01 | NewsFetcher returns FetchResult with articles; FAILED on bad key | unit (mock NewsApiClient) | `pytest tests/test_fetchers.py::test_news_fetcher -x` | Wave 0 |
| SIGNAL-01 | NewsAPI real articles returned for a query | integration (NEWS_API_KEY required) | `pytest tests/test_fetchers.py -m integration -k news` | Wave 0 |
| SIGNAL-02 | StockFetcher returns price data for a valid ticker | unit (mock asyncio.to_thread) | `pytest tests/test_fetchers.py::test_stock_fetcher -x` | Wave 0 |
| SIGNAL-03 | RedditFetcher returns posts; runs in async context | unit (mock asyncpraw.Reddit) | `pytest tests/test_fetchers.py::test_reddit_fetcher -x` | Wave 0 |
| SIGNAL-04 | EdgarFetcher returns text for a ticker; raises on missing EDGAR_IDENTITY | unit (mock Company) | `pytest tests/test_fetchers.py::test_edgar_fetcher -x` | Wave 0 |
| SIGNAL-05 | RSSFetcher parses a local feed fixture | unit (mock httpx) | `pytest tests/test_fetchers.py::test_rss_fetcher -x` | Wave 0 |
| SIGNAL-06 | TrendsFetcher degrades gracefully on timeout and exception | unit (mock trendspyg, simulate timeout) | `pytest tests/test_fetchers.py::test_trends_fetcher_degradation -x` | Wave 0 |
| SIGNAL-01..06 | fetch_all() runs all 6 in parallel; single failure does not block others | unit (inject 1 failing mock) | `pytest tests/test_fetchers.py::test_fetch_all_partial_failure -x` | Wave 0 |
| SIGNAL-01..06 | SQLite cache returns cached result; skips network call | unit | `pytest tests/test_fetchers.py::test_cache_hit -x` | Wave 0 |
| SIGNAL-01..06 | Market data ingested into market_data ChromaDB collection | integration (local ChromaDB) | `pytest tests/test_fetchers.py -m integration -k ingestion` | Wave 0 |

### Sampling Rate
- **Per task commit:** `pytest tests/test_fetchers.py -x -q`
- **Per wave merge:** `pytest tests/ -q`
- **Phase gate:** Full suite green before `/gsd:verify-work`

### Wave 0 Gaps

- [ ] `tests/test_fetchers.py` — covers SIGNAL-01 through SIGNAL-06 unit + integration tests
- [ ] `tests/conftest.py` — add fixtures: mock Reddit instance, mock NewsApiClient, sample RSS XML fixture, mock edgartools Company

*(Existing `tests/conftest.py` likely has ChromaDB fixtures from Phase 1 — extend rather than replace)*

---

## Sources

### Primary (HIGH confidence)
- PyPI: asyncpraw 7.8.1 — version, async context manager patterns
- PyPI: edgartools 5.23.2 — version, set_identity requirement, 9 req/sec rate limit
- PyPI: trendspyg 0.4.2 — version, 5-min TTL cache, CSV/RSS data sources
- PyPI: yfinance 1.2.0 — version, download() and Ticker API
- PyPI: newsapi-python 0.2.7 — version, synchronous-only, 3 endpoint methods
- PyPI: feedparser 6.0.10 — version, no native async
- asyncpraw readthedocs v7.8.1 — context manager patterns, FastAPI integration
- edgartools readthedocs (stable) — set_identity, rate limits, configuration

### Secondary (MEDIUM confidence)
- edgartools readthedocs performance guide — ThreadPoolExecutor pattern for batch processing, 9 req/sec default
- newsapi.org pricing page — 100 req/day free tier, developer-only limitation
- yfinance GitHub issue #2557 — concurrent download thread-safety concern; workaround: per-ticker Ticker objects
- FastAPI lifespan docs — recommended pattern for asyncpraw session lifecycle

### Tertiary (LOW confidence)
- trendspyg GitHub README — exact API surface (class vs function interface not confirmed from official source; must verify in plan 04-05)
- edgartools 10-K text extraction via `.items` — not explicitly documented in checked sources; inferred from library structure

---

## Metadata

**Confidence breakdown:**
- Standard stack (libraries + versions): HIGH — verified via PyPI
- Architecture (async patterns, wrapping sync libs, lifespan): HIGH — official Python docs + asyncpraw readthedocs
- SQLite cache design: HIGH — aiosqlite is well-documented; schema is straightforward
- edgartools text extraction: MEDIUM — version and identity requirement confirmed; exact text accessor for 10-K narrative needs plan-time validation
- trendspyg API surface: LOW — library exists and version confirmed; exact method interface must be verified against source in plan 04-05
- Pitfalls (event loop, thread safety, rate limits): HIGH — each grounded in official docs or known filed issues

**Research date:** 2026-03-15
**Valid until:** 2026-04-15 (trendspyg and edgartools move fast — re-verify if >30 days)
