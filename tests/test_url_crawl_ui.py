"""Unit tests for URL crawl block in render_docs_section() (sidebar.py).

Tests use unittest.mock to patch streamlit and ingestion.manager so no
Streamlit runtime or network calls are required.

6 tests cover:
    - URL text input renders with key="url_input"
    - Crawl button disabled when url_input is empty
    - Invalid scheme shows inline warning
    - Successful crawl calls ingest + shows status complete
    - Failed crawl shows status error
    - URL input clears on success
"""

from __future__ import annotations

from unittest.mock import MagicMock, patch

from business_generator.ingestion.pipeline import IngestStatus, IngestResult


# ---------------------------------------------------------------------------
# Shared helpers
# ---------------------------------------------------------------------------


def _make_ingest_result(status: IngestStatus, chunks: int = 5, error: str | None = None) -> IngestResult:
    """Return a minimal IngestResult for testing."""
    return IngestResult(
        status=status,
        doc_id="sha256:abc123",
        filename="url",
        chunks_stored=chunks,
        chunks_discarded=0,
        error=error,
    )


def _make_mock_st(session_state: dict | None = None) -> MagicMock:
    """Build a mock streamlit with common defaults."""
    mock_st = MagicMock()
    mock_st.session_state = session_state if session_state is not None else {}
    # col1 (index 0) = text input column, col2 (index 1) = Crawl button column
    col1 = MagicMock()
    col2 = MagicMock()
    mock_st.columns.return_value = (col1, col2)
    # Default: col1.text_input returns empty string (no URL typed)
    col1.text_input.return_value = ""
    # Default: col2.button returns False (not clicked)
    col2.button.return_value = False
    return mock_st


def _make_status_mock(mock_st: MagicMock) -> MagicMock:
    """Attach a status context manager to mock_st and return the status ctx."""
    status_ctx = MagicMock()
    mock_st.status.return_value.__enter__ = MagicMock(return_value=status_ctx)
    mock_st.status.return_value.__exit__ = MagicMock(return_value=False)
    return status_ctx


# ---------------------------------------------------------------------------
# Test 1: URL input renders with key="url_input"
# ---------------------------------------------------------------------------


def test_url_input_renders():
    """render_docs_section() calls text_input with key='url_input'."""
    mock_st = _make_mock_st({"url_input": ""})

    with (
        patch("business_generator.dashboard.sidebar.st", mock_st),
        patch(
            "business_generator.dashboard.sidebar.ingest",
            return_value=_make_ingest_result(IngestStatus.SUCCESS),
        ),
        patch(
            "business_generator.dashboard.sidebar.list_ingested_documents",
            return_value=[],
        ),
    ):
        from business_generator.dashboard import sidebar
        sidebar.render_docs_section()

    # col1.text_input must have been called with key="url_input"
    col1 = mock_st.columns.return_value[0]
    url_input_calls = [
        c for c in col1.text_input.call_args_list
        if c[1].get("key") == "url_input"
    ]
    assert len(url_input_calls) >= 1, (
        f"Expected text_input(key='url_input') to be called; calls: {col1.text_input.call_args_list}"
    )


# ---------------------------------------------------------------------------
# Test 2: Crawl button disabled when url_input is empty
# ---------------------------------------------------------------------------


def test_crawl_button_disabled_when_empty():
    """Crawl button is rendered with disabled=True when url_input is ''."""
    mock_st = _make_mock_st({"url_input": ""})
    col1, col2 = mock_st.columns.return_value
    col1.text_input.return_value = ""

    with (
        patch("business_generator.dashboard.sidebar.st", mock_st),
        patch(
            "business_generator.dashboard.sidebar.ingest",
            return_value=_make_ingest_result(IngestStatus.SUCCESS),
        ),
        patch(
            "business_generator.dashboard.sidebar.list_ingested_documents",
            return_value=[],
        ),
    ):
        from business_generator.dashboard import sidebar
        sidebar.render_docs_section()

    # col2.button must have been called with disabled=True
    crawl_calls = [
        c for c in col2.button.call_args_list
        if c[0] and c[0][0] == "Crawl"
    ]
    assert len(crawl_calls) >= 1, f"Expected Crawl button call; got: {col2.button.call_args_list}"
    assert crawl_calls[0][1].get("disabled") is True, (
        f"Expected Crawl button disabled=True; got: {crawl_calls[0][1]}"
    )


# ---------------------------------------------------------------------------
# Test 3: Invalid scheme shows inline warning
# ---------------------------------------------------------------------------


def test_invalid_scheme_shows_warning():
    """st.warning called with 'http' hint when url_input has non-http scheme."""
    mock_st = _make_mock_st({"url_input": "ftp://bad.com"})
    col1, col2 = mock_st.columns.return_value
    col1.text_input.return_value = "ftp://bad.com"

    with (
        patch("business_generator.dashboard.sidebar.st", mock_st),
        patch(
            "business_generator.dashboard.sidebar.ingest",
            return_value=_make_ingest_result(IngestStatus.SUCCESS),
        ),
        patch(
            "business_generator.dashboard.sidebar.list_ingested_documents",
            return_value=[],
        ),
    ):
        from business_generator.dashboard import sidebar
        sidebar.render_docs_section()

    # st.warning should have been called with a message containing "http"
    assert mock_st.warning.called, "Expected st.warning to be called"
    warning_msg = mock_st.warning.call_args[0][0]
    assert "http" in warning_msg.lower(), (
        f"Expected warning message to contain 'http'; got: {warning_msg!r}"
    )


# ---------------------------------------------------------------------------
# Test 4: Successful crawl calls ingest + status complete + "chunks indexed"
# ---------------------------------------------------------------------------


def test_successful_crawl_calls_ingest():
    """On crawl click with valid URL and SUCCESS result, ingest called + status complete."""
    mock_st = _make_mock_st({"url_input": "https://example.com", "url_crawling": False})
    col1, col2 = mock_st.columns.return_value
    col1.text_input.return_value = "https://example.com"
    col2.button.return_value = True  # simulate click

    status_ctx = _make_status_mock(mock_st)

    success_result = _make_ingest_result(IngestStatus.SUCCESS, chunks=7)

    with (
        patch("business_generator.dashboard.sidebar.st", mock_st),
        patch(
            "business_generator.dashboard.sidebar.ingest",
            return_value=success_result,
        ) as mock_ingest,
        patch(
            "business_generator.dashboard.sidebar.list_ingested_documents",
            return_value=[],
        ),
    ):
        from business_generator.dashboard import sidebar
        sidebar.render_docs_section()

    # ingest called with url=
    mock_ingest.assert_called_once_with(url="https://example.com")

    # status.update called with state="complete"
    status_ctx.update.assert_called()
    call_kwargs = status_ctx.update.call_args[1]
    assert call_kwargs.get("state") == "complete", (
        f"Expected state='complete'; got: {call_kwargs}"
    )
    assert "chunks indexed" in call_kwargs.get("label", "").lower(), (
        f"Expected 'chunks indexed' in label; got: {call_kwargs.get('label')!r}"
    )


# ---------------------------------------------------------------------------
# Test 5: Failed crawl shows status error
# ---------------------------------------------------------------------------


def test_failed_crawl_shows_error():
    """On crawl click with FAILURE result, status.update called with state='error'."""
    mock_st = _make_mock_st({"url_input": "https://example.com", "url_crawling": False})
    col1, col2 = mock_st.columns.return_value
    col1.text_input.return_value = "https://example.com"
    col2.button.return_value = True

    status_ctx = _make_status_mock(mock_st)

    failure_result = _make_ingest_result(
        IngestStatus.FAILURE, chunks=0, error="network timeout"
    )

    with (
        patch("business_generator.dashboard.sidebar.st", mock_st),
        patch(
            "business_generator.dashboard.sidebar.ingest",
            return_value=failure_result,
        ),
        patch(
            "business_generator.dashboard.sidebar.list_ingested_documents",
            return_value=[],
        ),
    ):
        from business_generator.dashboard import sidebar
        sidebar.render_docs_section()

    status_ctx.update.assert_called()
    call_kwargs = status_ctx.update.call_args[1]
    assert call_kwargs.get("state") == "error", (
        f"Expected state='error'; got: {call_kwargs}"
    )


# ---------------------------------------------------------------------------
# Test 6: URL input clears on success (session_state["url_input"] == "")
# ---------------------------------------------------------------------------


def test_url_input_clears_on_success():
    """After successful crawl, session_state['url_input'] is set to ''."""
    mock_st = _make_mock_st({"url_input": "https://example.com", "url_crawling": False})
    col1, col2 = mock_st.columns.return_value
    col1.text_input.return_value = "https://example.com"
    col2.button.return_value = True

    _make_status_mock(mock_st)

    success_result = _make_ingest_result(IngestStatus.SUCCESS, chunks=3)

    with (
        patch("business_generator.dashboard.sidebar.st", mock_st),
        patch(
            "business_generator.dashboard.sidebar.ingest",
            return_value=success_result,
        ),
        patch(
            "business_generator.dashboard.sidebar.list_ingested_documents",
            return_value=[],
        ),
    ):
        from business_generator.dashboard import sidebar
        sidebar.render_docs_section()

    assert mock_st.session_state.get("url_input") == "", (
        f"Expected url_input=''; got: {mock_st.session_state.get('url_input')!r}"
    )
