"""Chart extractor for REPORT-03 — pure function that reads FusedChunk data
and builds Plotly figure specifications.

Exports:
    extract_charts  — Return a ChartSpec list from a FusedChunk list.
"""
from __future__ import annotations

import io
from collections import Counter

import pandas as pd
import plotly.graph_objects as go

from business_generator.analyzer import ChartSpec
from business_generator.retrieval.score_fusion import FusedChunk


# ---------------------------------------------------------------------------
# Private chart builders
# ---------------------------------------------------------------------------


def _build_stock_charts(chunks: list[FusedChunk]) -> list[ChartSpec]:
    """Build line charts from yfinance OHLCV chunks.

    One ChartSpec per ticker. Chunks with < 2 OHLCV rows are silently skipped.
    """
    stock_chunks = [c for c in chunks if c.metadata.get("source") == "yfinance"]

    # Group by ticker
    by_ticker: dict[str, list[FusedChunk]] = {}
    for chunk in stock_chunks:
        ticker = chunk.metadata.get("ticker", "UNKNOWN")
        by_ticker.setdefault(ticker, []).append(chunk)

    charts: list[ChartSpec] = []
    for ticker, ticker_chunks in by_ticker.items():
        # Use first chunk for this ticker (one chunk per ticker from StockFetcher)
        chunk = ticker_chunks[0]
        text = chunk.text

        # Strip the header line ("AAPL price history (1y):") before parsing CSV
        lines = text.split("\n", 1)
        if len(lines) < 2:
            continue  # no CSV body — skip silently
        csv_body = lines[1].strip()

        try:
            df = pd.read_csv(io.StringIO(csv_body))
        except Exception:
            continue  # unparseable CSV — skip silently

        if len(df) < 2:
            continue  # < 2 data points — skip silently

        dates = df["Date"].tolist()
        closes = df["Close"].tolist()

        fig = go.Figure(
            data=[go.Scatter(x=dates, y=closes, mode="lines", name="Close")],
            layout=go.Layout(
                title=f"{ticker} Price History",
                xaxis_title="Date",
                yaxis_title="Price (USD)",
            ),
        )
        charts.append(
            ChartSpec(chart_type="line", title=f"{ticker} Price History", data=fig.to_dict())
        )

    return charts


def _build_edgar_charts(chunks: list[FusedChunk]) -> list[ChartSpec]:
    """Build a bar chart from EDGAR filing chunks grouped by form type.

    Returns a single ChartSpec if there are >= 2 EDGAR chunks, else returns [].
    """
    edgar_chunks = [c for c in chunks if c.metadata.get("source") == "edgar"]

    if len(edgar_chunks) < 2:
        return []

    form_counts = Counter(c.metadata.get("form", "UNKNOWN") for c in edgar_chunks)

    fig = go.Figure(
        data=[go.Bar(x=list(form_counts.keys()), y=list(form_counts.values()))],
        layout=go.Layout(
            title="SEC Filing Distribution",
            xaxis_title="Filing Type",
            yaxis_title="Count",
        ),
    )
    return [ChartSpec(chart_type="bar", title="SEC Filing Distribution", data=fig.to_dict())]


def _build_sentiment_charts(chunks: list[FusedChunk]) -> list[ChartSpec]:
    """Build a bar chart from Reddit chunks using upvotes as sentiment proxy.

    Reddit metadata has no date field — using ordinal labels as x-axis;
    upvotes used as sentiment proxy.

    Returns a single ChartSpec if there are >= 2 Reddit chunks, else returns [].
    """
    reddit_chunks = [c for c in chunks if c.metadata.get("source") == "reddit"]

    if len(reddit_chunks) < 2:
        return []

    labels = [f"Post {i + 1}" for i in range(len(reddit_chunks))]
    scores = [int(c.metadata.get("score", 0)) for c in reddit_chunks]

    fig = go.Figure(
        data=[go.Bar(x=labels, y=scores)],
        layout=go.Layout(
            title="Reddit Sentiment Signal (Upvotes)",
            xaxis_title="Post",
            yaxis_title="Upvotes (proxy)",
        ),
    )
    return [
        ChartSpec(
            chart_type="bar",
            title="Reddit Sentiment Signal (Upvotes)",
            data=fig.to_dict(),
        )
    ]


def _parse_traffic(traffic_str: str) -> int | None:
    """Parse Google Trends traffic string into an integer.

    Handles suffixes: 'M+' (millions), 'K+' (thousands).
    Returns None if parsing fails.
    """
    s = traffic_str.strip()
    try:
        if s.endswith("M+"):
            return int(float(s[:-2]) * 1_000_000)
        if s.endswith("K+"):
            return int(float(s[:-2]) * 1_000)
        # Attempt plain numeric parse
        return int(float(s))
    except (ValueError, AttributeError):
        return None


def _build_trends_charts(chunks: list[FusedChunk]) -> list[ChartSpec]:
    """Build a line chart from Google Trends chunks.

    Traffic strings that fail to parse are silently excluded.
    Returns a single ChartSpec if there are >= 2 valid data points, else returns [].
    """
    trends_chunks = [c for c in chunks if c.metadata.get("source") == "trends"]

    # Parse traffic values, keeping only valid ones
    valid_pairs: list[tuple[str, int]] = []
    for i, chunk in enumerate(trends_chunks):
        traffic_raw = chunk.metadata.get("traffic", "0")
        parsed = _parse_traffic(traffic_raw)
        if parsed is not None:
            trend_label = chunk.metadata.get("trend", f"trend-{i}")
            valid_pairs.append((trend_label, parsed))

    if len(valid_pairs) < 2:
        return []

    trend_labels = [p[0] for p in valid_pairs]
    traffic_vals = [p[1] for p in valid_pairs]

    fig = go.Figure(
        data=[go.Scatter(x=trend_labels, y=traffic_vals, mode="lines+markers")],
        layout=go.Layout(
            title="Google Trends Interest",
            xaxis_title="Trend Topic",
            yaxis_title="Relative Interest",
        ),
    )
    return [ChartSpec(chart_type="line", title="Google Trends Interest", data=fig.to_dict())]


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------


def extract_charts(chunks: list[FusedChunk]) -> list[ChartSpec]:
    """Extract Plotly ChartSpecs from a list of FusedChunks.

    Dispatches to per-source chart builders. Silently skips sources with
    insufficient data (< 2 data points).

    Args:
        chunks: List of FusedChunk objects from score fusion retrieval.

    Returns:
        List of ChartSpec objects with serialized Plotly figure data.
        Each ChartSpec.data is a plain dict; go.Figure(chart_spec.data) reconstructs
        without error.
    """
    charts: list[ChartSpec] = []
    charts += _build_stock_charts(chunks)
    charts += _build_sentiment_charts(chunks)
    charts += _build_trends_charts(chunks)
    charts += _build_edgar_charts(chunks)
    return charts
