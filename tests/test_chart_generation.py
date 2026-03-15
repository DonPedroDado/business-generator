"""Tests for REPORT-03 chart extractor — extract_charts pure function."""
import pytest
import plotly.graph_objects as go

from business_generator.retrieval.score_fusion import FusedChunk
from business_generator.report.charts import extract_charts
from business_generator.analyzer import ChartSpec


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

def _make_stock_chunk(ticker: str, num_rows: int) -> FusedChunk:
    """Build a yfinance FusedChunk with a CSV body of `num_rows` OHLCV rows."""
    header = f"{ticker} price history (1y):\nDate,Open,High,Low,Close,Volume\n"
    rows = ""
    for i in range(num_rows):
        rows += f"2026-01-{i+1:02d},{100+i},{105+i},{95+i},{102+i},{1000000}\n"
    text = header + rows
    return FusedChunk(
        text=text,
        fused_score=0.9,
        source_collection="market_data",
        doc_id=f"{ticker}::chunk::0",
        metadata={"source": "yfinance", "ticker": ticker, "source_url": "", "period": "1y"},
    )


def _make_edgar_chunk(ticker: str, form: str) -> FusedChunk:
    """Build an EDGAR FusedChunk."""
    return FusedChunk(
        text=f"{form} filing for {ticker}",
        fused_score=0.8,
        source_collection="market_data",
        doc_id=f"edgar::{ticker}::{form}::chunk::0",
        metadata={"source": "edgar", "ticker": ticker, "form": form, "source_url": "", "company": f"{ticker} Inc."},
    )


def _make_reddit_chunk(score: int, idx: int) -> FusedChunk:
    """Build a Reddit FusedChunk."""
    return FusedChunk(
        text=f"Reddit post {idx} about market.",
        fused_score=0.7,
        source_collection="market_data",
        doc_id=f"reddit::chunk::{idx}",
        metadata={"source": "reddit", "source_url": f"https://reddit.com/{idx}", "title": f"Post {idx}", "score": score, "subreddits": "investing"},
    )


def _make_trends_chunk(trend: str, traffic: str, idx: int) -> FusedChunk:
    """Build a Google Trends FusedChunk."""
    return FusedChunk(
        text=f"Trending topic: {trend}",
        fused_score=0.75,
        source_collection="market_data",
        doc_id=f"trends::chunk::{idx}",
        metadata={"source": "trends", "source_url": "", "query": "AI", "trend": trend, "traffic": traffic},
    )


# ---------------------------------------------------------------------------
# Task 1: Stock line chart tests
# ---------------------------------------------------------------------------

def test_chart_extractor_stock_line_chart():
    """A stock chunk with >= 2 data rows produces a ChartSpec with chart_type='line' (REPORT-03)."""
    chunk = _make_stock_chunk("AAPL", 3)
    charts = extract_charts([chunk])
    stock_charts = [c for c in charts if c.chart_type == "line" and "AAPL" in c.title]
    assert len(stock_charts) == 1
    assert stock_charts[0].chart_type == "line"
    assert "AAPL" in stock_charts[0].title


def test_chart_spec_data_is_plotly_figure_dict():
    """go.Figure(chart_spec.data) reconstructs from the ChartSpec.data dict without error."""
    chunk = _make_stock_chunk("AAPL", 3)
    charts = extract_charts([chunk])
    stock_charts = [c for c in charts if c.chart_type == "line" and "AAPL" in c.title]
    assert len(stock_charts) == 1
    chart_spec = stock_charts[0]
    assert isinstance(chart_spec.data, dict)
    # Must reconstruct without error
    fig = go.Figure(chart_spec.data)
    assert fig is not None


def test_chart_extractor_skips_insufficient_data():
    """A stock chunk with fewer than 2 data points produces no ChartSpec."""
    chunk_1_row = _make_stock_chunk("AAPL", 1)
    charts = extract_charts([chunk_1_row])
    stock_charts = [c for c in charts if "AAPL" in c.title]
    assert len(stock_charts) == 0


# ---------------------------------------------------------------------------
# Task 1: EDGAR bar chart tests
# ---------------------------------------------------------------------------

def test_chart_extractor_edgar_bar_chart():
    """Two EDGAR chunks produce a ChartSpec with chart_type='bar' and 'SEC Filing' in title."""
    chunks = [
        _make_edgar_chunk("AAPL", "10-K"),
        _make_edgar_chunk("AAPL", "10-K"),
        _make_edgar_chunk("AAPL", "10-Q"),
    ]
    charts = extract_charts(chunks)
    edgar_charts = [c for c in charts if c.chart_type == "bar" and "SEC Filing" in c.title]
    assert len(edgar_charts) == 1
    assert edgar_charts[0].chart_type == "bar"
    assert "SEC Filing" in edgar_charts[0].title


def test_chart_extractor_edgar_empty_returns_no_chart():
    """No EDGAR chunks produces no EDGAR ChartSpec."""
    charts = extract_charts([])
    edgar_charts = [c for c in charts if "SEC Filing" in c.title]
    assert len(edgar_charts) == 0


def test_chart_extractor_edgar_single_chunk_skipped():
    """A single EDGAR chunk (< 2 data points) produces no ChartSpec."""
    chunk = _make_edgar_chunk("AAPL", "10-K")
    charts = extract_charts([chunk])
    edgar_charts = [c for c in charts if "SEC Filing" in c.title]
    assert len(edgar_charts) == 0


# ---------------------------------------------------------------------------
# Task 2: Reddit sentiment chart tests
# ---------------------------------------------------------------------------

def test_chart_extractor_sentiment_bar_chart():
    """Two Reddit chunks produce a ChartSpec with chart_type='bar'."""
    chunks = [
        _make_reddit_chunk(score=150, idx=0),
        _make_reddit_chunk(score=42, idx=1),
    ]
    charts = extract_charts(chunks)
    sentiment_charts = [c for c in charts if c.chart_type == "bar" and "Sentiment" in c.title]
    assert len(sentiment_charts) == 1
    assert sentiment_charts[0].chart_type == "bar"


def test_chart_extractor_sentiment_single_chunk_skipped():
    """A single Reddit chunk (< 2 data points) produces no ChartSpec."""
    chunk = _make_reddit_chunk(score=10, idx=0)
    charts = extract_charts([chunk])
    sentiment_charts = [c for c in charts if "Sentiment" in c.title]
    assert len(sentiment_charts) == 0


# ---------------------------------------------------------------------------
# Task 2: Google Trends chart tests
# ---------------------------------------------------------------------------

def test_chart_extractor_trends_line_chart():
    """Two Trends chunks with parseable traffic produce a ChartSpec with chart_type='line'."""
    chunks = [
        _make_trends_chunk("AI tools", "2M+", 0),
        _make_trends_chunk("Machine learning", "500K+", 1),
    ]
    charts = extract_charts(chunks)
    trends_charts = [c for c in charts if c.chart_type == "line" and "Trends" in c.title]
    assert len(trends_charts) == 1
    assert trends_charts[0].chart_type == "line"


def test_chart_extractor_trends_unparseable_traffic_skipped():
    """Trends chunks with unparseable traffic strings produce no ChartSpec."""
    chunks = [
        _make_trends_chunk("AI tools", "N/A", 0),
        _make_trends_chunk("Machine learning", "N/A", 1),
    ]
    charts = extract_charts(chunks)
    trends_charts = [c for c in charts if "Trends" in c.title]
    assert len(trends_charts) == 0


# ---------------------------------------------------------------------------
# Integration: extract_charts aggregates all 4 types
# ---------------------------------------------------------------------------

def test_extract_charts_aggregates_all_types():
    """extract_charts returns charts from all 4 builder types in a mixed chunk list."""
    chunks = [
        _make_stock_chunk("AAPL", 3),
        _make_reddit_chunk(score=100, idx=0),
        _make_reddit_chunk(score=50, idx=1),
        _make_trends_chunk("AI tools", "1M+", 0),
        _make_trends_chunk("Fintech", "300K+", 1),
        _make_edgar_chunk("AAPL", "10-K"),
        _make_edgar_chunk("AAPL", "10-Q"),
    ]
    charts = extract_charts(chunks)
    chart_types = [c.chart_type for c in charts]
    # Should have at least one of each type
    assert "line" in chart_types  # stock or trends
    assert "bar" in chart_types   # sentiment or EDGAR
    # All ChartSpec.data must be dicts that reconstruct without error
    for chart in charts:
        assert isinstance(chart.data, dict)
        fig = go.Figure(chart.data)
        assert fig is not None
