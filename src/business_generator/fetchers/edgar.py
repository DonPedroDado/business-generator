"""EdgarFetcher — SEC EDGAR 10-K/10-Q filing text via edgartools + asyncio.to_thread.

set_identity() is called once at __init__ time (not per fetch).
8-K excluded per CONTEXT.md locked decision — 10-K and 10-Q only.
Max 1 filing per form per ticker (latest(1)) — balances coverage vs chunking overhead.
"""
from __future__ import annotations

import asyncio
import os

from business_generator.fetchers.base import BaseFetcher, FetchResult, FetchStatus

_FILING_FORMS = ["10-K", "10-Q"]  # 8-K excluded per CONTEXT.md locked decision

# Import at module level for patchability in tests
try:
    from edgar import Company, set_identity
except ImportError:  # pragma: no cover
    Company = None  # type: ignore[assignment,misc]
    set_identity = None  # type: ignore[assignment]


class EdgarFetcher(BaseFetcher):
    source_name = "edgar"

    def __init__(
        self,
        tickers: list[str] | None = None,
        edgar_identity: str | None = None,
    ):
        self._tickers = [t.upper() for t in (tickers or [])]
        self._identity = edgar_identity or os.environ.get("EDGAR_IDENTITY")
        if self._identity and set_identity is not None:
            try:
                set_identity(self._identity)
            except Exception:
                pass  # SKIPPED result returned in fetch() if identity remains unconfigured

    def _fetch_ticker_sync(self, ticker: str) -> list[tuple[str, dict]]:
        """Synchronous — call via asyncio.to_thread. Returns list of (text, metadata)."""
        company = Company(ticker)
        results = []
        for form in _FILING_FORMS:
            filing = company.get_filings(form=form).latest(1)
            if not filing:
                continue
            # latest(1) may return a Filings object or single Filing — handle both
            filings_iter = filing if hasattr(filing, "__iter__") else [filing]
            for f in filings_iter:
                obj = f.obj()
                text = getattr(obj, "text", "") or ""
                if not text:
                    continue
                company_name = getattr(company, "name", None) or ticker
                results.append(
                    (
                        text,
                        {
                            "source": "edgar",
                            "ticker": ticker,
                            "form": form,
                            "source_url": "",
                            "company": str(company_name),
                        },
                    )
                )
        return results

    async def fetch(self, query: str) -> FetchResult:
        if not self._identity:
            return FetchResult(
                source=self.source_name,
                status=FetchStatus.SKIPPED,
                error="EDGAR_IDENTITY not configured",
            )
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
                for text, meta in result:
                    documents.append(text)
                    metadatas.append(meta)

        if not documents and errors:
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
