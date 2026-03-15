"""StockFetcher — per-ticker yfinance price history via asyncio.to_thread.

Thread-safety: Each ticker uses its own yf.Ticker object in a separate
asyncio.to_thread call (one call per ticker, then asyncio.gather).
Ref: yfinance#2557 — yf.download([list]) is not thread-safe.
"""
from __future__ import annotations

import asyncio

import yfinance as yf

from business_generator.fetchers.base import BaseFetcher, FetchResult, FetchStatus


class StockFetcher(BaseFetcher):
    source_name = "yfinance"
    _PERIOD = "1y"  # 1-year price history per fetch

    def __init__(self, tickers: list[str] | None = None):
        self._tickers = [t.upper() for t in (tickers or [])]

    def _fetch_ticker_sync(self, ticker: str) -> tuple[str, dict]:
        """Synchronous — call via asyncio.to_thread."""
        hist = yf.Ticker(ticker).history(period=self._PERIOD)
        if hist.empty:
            raise ValueError(f"No price history for {ticker}")
        csv_text = hist.reset_index().to_csv(index=False)
        doc = f"{ticker} price history ({self._PERIOD}):\n{csv_text}"
        meta = {
            "source": "yfinance",
            "ticker": ticker,
            "source_url": "",
            "period": self._PERIOD,
        }
        return doc, meta

    async def fetch(self, query: str) -> FetchResult:
        if not self._tickers:
            return FetchResult(
                source=self.source_name,
                status=FetchStatus.SKIPPED,
                error="No tickers configured",
            )

        tasks = [
            asyncio.to_thread(self._fetch_ticker_sync, ticker)
            for ticker in self._tickers
        ]
        raw = await asyncio.gather(*tasks, return_exceptions=True)

        documents, metadatas, errors = [], [], []
        for ticker, result in zip(self._tickers, raw):
            if isinstance(result, Exception):
                errors.append(f"{ticker}: {result}")
            else:
                doc, meta = result
                documents.append(doc)
                metadatas.append(meta)

        if not documents:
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
