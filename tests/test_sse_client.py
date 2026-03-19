"""Unit tests for stream_analysis() fault tolerance — DASH-05, SIGNAL-01..06."""

import json
import pytest
from unittest.mock import MagicMock, patch


# ---------------------------------------------------------------------------
# Test helpers
# ---------------------------------------------------------------------------

def make_sse_line(stage, status, message, elapsed_s=0.1, payload=None):
    """Build a single SSE data line matching the backend wire format."""
    event = {
        "stage": stage,
        "status": status,
        "message": message,
        "elapsed_s": elapsed_s,
        "payload": payload or {},
    }
    return f"data: {json.dumps(event)}"


def make_mock_stream(lines):
    """Return a mock usable as: with httpx.stream(...) as response."""
    mock_response = MagicMock()
    mock_response.raise_for_status.return_value = None
    mock_response.iter_lines.return_value = iter(lines)
    mock_cm = MagicMock()
    mock_cm.__enter__ = MagicMock(return_value=mock_response)
    mock_cm.__exit__ = MagicMock(return_value=False)
    return mock_cm


# ---------------------------------------------------------------------------
# Test scenarios
# ---------------------------------------------------------------------------

def test_partial_failure_completes():
    """2 failed + 4 done fetch events — analysis must complete and return payload."""
    from business_generator.dashboard.sse_client import stream_analysis
    expected_payload = {"narrative": "Test report", "charts_data": []}
    lines = [
        make_sse_line("news", "failed", "News fetch failed: no API key"),
        make_sse_line("stock", "done", "Stock data fetched", 1.2),
        make_sse_line("reddit", "failed", "Reddit auth error"),
        make_sse_line("edgar", "done", "Edgar data fetched", 0.8),
        make_sse_line("rss", "done", "RSS data fetched", 0.3),
        make_sse_line("trends", "done", "Trends fetched", 2.1),
        make_sse_line("blend", "done", "Blend complete", 0.4),
        make_sse_line("report", "done", "Report generated", 5.0),
        make_sse_line("done", "done", "Pipeline complete", 9.9, payload=expected_payload),
    ]
    stage_log = MagicMock()
    with patch("httpx.stream", return_value=make_mock_stream(lines)):
        result = stream_analysis("test question", 0.5, stage_log)
    assert result == expected_payload


def test_all_sources_failed_aborts():
    """All 6 fetchers fail then backend emits stage=error — must raise RuntimeError."""
    from business_generator.dashboard.sse_client import stream_analysis
    lines = [
        make_sse_line("news", "failed", "News failed"),
        make_sse_line("stock", "failed", "Stock failed"),
        make_sse_line("reddit", "failed", "Reddit failed"),
        make_sse_line("edgar", "failed", "Edgar failed"),
        make_sse_line("rss", "failed", "RSS failed"),
        make_sse_line("trends", "failed", "Trends failed"),
        make_sse_line("error", "failed", "All sources failed — cannot proceed"),
    ]
    stage_log = MagicMock()
    with patch("httpx.stream", return_value=make_mock_stream(lines)):
        with pytest.raises(RuntimeError, match="All sources failed"):
            stream_analysis("q", 0.5, stage_log)


def test_terminal_error_raises():
    """Single stage=error event raises RuntimeError; prior failed fetches do not."""
    from business_generator.dashboard.sse_client import stream_analysis
    lines = [
        make_sse_line("news", "failed", "News failed"),
        make_sse_line("error", "failed", "Pipeline error: ingestion failed"),
    ]
    stage_log = MagicMock()
    with patch("httpx.stream", return_value=make_mock_stream(lines)):
        with pytest.raises(RuntimeError, match="Pipeline error"):
            stream_analysis("q", 0.5, stage_log)


def test_stage_log_updates_during_stream():
    """Failed fetch events must update stage log with ✗ entry."""
    from business_generator.dashboard.sse_client import stream_analysis
    lines = [
        make_sse_line("news", "failed", "News API unavailable"),
        make_sse_line("done", "done", "Pipeline complete", payload={}),
    ]
    stage_log = MagicMock()
    with patch("httpx.stream", return_value=make_mock_stream(lines)):
        stream_analysis("q", 0.5, stage_log)
    # After the news failed event, markdown() must have been called with ✗ entry
    assert stage_log.markdown.call_count >= 1
    first_call_arg = stage_log.markdown.call_args_list[0][0][0]
    assert "✗ News API unavailable" in first_call_arg


def test_incomplete_stream_raises():
    """Stream ending without done or error event must raise RuntimeError."""
    from business_generator.dashboard.sse_client import stream_analysis
    lines = [
        make_sse_line("news", "done", "News fetched"),
        # Stream ends without stage=done
    ]
    stage_log = MagicMock()
    with patch("httpx.stream", return_value=make_mock_stream(lines)):
        with pytest.raises(RuntimeError, match="Stream ended without a completion event"):
            stream_analysis("q", 0.5, stage_log)
