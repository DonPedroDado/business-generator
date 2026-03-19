"""Unit tests for Run Analysis identity guard in main_area.py.

Tests use sys.modules patching to intercept deferred imports inside
render_main_area() (streamlit is imported inside the function body).

3 tests cover:
    - Button disabled=True + help tooltip when get_active() returns None
    - Tooltip present when no identity; tooltip absent when identity exists
    - Button disabled=True with help=None when analysis is already running
"""

from __future__ import annotations

import sys
from unittest.mock import MagicMock, patch

from business_generator.identity.models import CompanyIdentity


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _make_identity() -> CompanyIdentity:
    """Return a minimal valid CompanyIdentity."""
    return CompanyIdentity(
        company_name="Acme Corp",
        industry="Technology",
        core_products=["Widget A"],
        differentiators=["Best quality"],
        strategic_priorities=["Expand market"],
        additional_context=None,
    )


def _make_mock_st(session_state: dict | None = None) -> MagicMock:
    """Build a mock streamlit with common defaults."""
    mock_st = MagicMock()
    mock_st.session_state = session_state if session_state is not None else {}
    mock_st.slider.return_value = 70
    mock_st.text_area.return_value = ""
    mock_st.button.return_value = False
    return mock_st


def _call_render_main_area(mock_st: MagicMock, get_active_return) -> None:
    """
    Patch sys.modules so deferred imports inside render_main_area() resolve to
    mocks, then call render_main_area().

    render_main_area() does deferred imports inside the function body:
        import streamlit as st
        from business_generator.dashboard.sse_client import stream_analysis
        from business_generator.dashboard.history_db import save_analysis

    We patch sys.modules for streamlit and create fake module objects for
    sse_client and history_db so those from-imports resolve to our mocks.

    main_area also has a module-level import:
        from business_generator.identity.store import get_active

    We patch that name directly on the module object AFTER import so the
    function body sees the mock when calling get_active().
    """
    import importlib
    mock_stream = MagicMock()
    mock_save = MagicMock()
    mock_go = MagicMock()

    # Build mock module objects for the deferred from-imports
    mock_sse_client_mod = MagicMock()
    mock_sse_client_mod.stream_analysis = mock_stream
    mock_history_db_mod = MagicMock()
    mock_history_db_mod.save_analysis = mock_save

    sys_modules_patch = {
        "streamlit": mock_st,
        "plotly": MagicMock(),
        "plotly.graph_objects": mock_go,
        "business_generator.dashboard.sse_client": mock_sse_client_mod,
        "business_generator.dashboard.history_db": mock_history_db_mod,
    }

    with patch.dict("sys.modules", sys_modules_patch):
        from business_generator.dashboard import main_area
        # Patch get_active directly on the already-imported module object
        # so the function body's call to get_active() hits our mock
        with patch.object(main_area, "get_active", return_value=get_active_return):
            main_area.render_main_area()


# ---------------------------------------------------------------------------
# Test 1: Button disabled when no identity
# ---------------------------------------------------------------------------


def test_button_disabled_when_no_identity():
    """Run Analysis button disabled=True when get_active() returns None."""
    mock_st = _make_mock_st({"analysis_running": False})

    _call_render_main_area(mock_st, get_active_return=None)

    # Find the "Run Analysis" button call
    run_calls = [
        c for c in mock_st.button.call_args_list
        if c[0] and c[0][0] == "Run Analysis"
    ]
    assert len(run_calls) >= 1, (
        f"Expected 'Run Analysis' button call; got: {mock_st.button.call_args_list}"
    )
    call_kwargs = run_calls[0][1]
    assert call_kwargs.get("disabled") is True, (
        f"Expected disabled=True when no identity; got: {call_kwargs}"
    )


# ---------------------------------------------------------------------------
# Test 2: Tooltip present when no identity; absent when identity exists
# ---------------------------------------------------------------------------


def test_tooltip_shown_only_when_no_identity():
    """help='Pin a company identity first' when no identity; help=None when identity exists."""
    # First call: no identity
    mock_st_no_id = _make_mock_st({"analysis_running": False})
    _call_render_main_area(mock_st_no_id, get_active_return=None)

    run_calls_no_id = [
        c for c in mock_st_no_id.button.call_args_list
        if c[0] and c[0][0] == "Run Analysis"
    ]
    assert len(run_calls_no_id) >= 1
    assert run_calls_no_id[0][1].get("help") == "Pin a company identity first", (
        f"Expected tooltip when no identity; got: {run_calls_no_id[0][1].get('help')!r}"
    )

    # Second call: identity exists
    mock_st_with_id = _make_mock_st({"analysis_running": False})
    _call_render_main_area(mock_st_with_id, get_active_return=_make_identity())

    run_calls_with_id = [
        c for c in mock_st_with_id.button.call_args_list
        if c[0] and c[0][0] == "Run Analysis"
    ]
    assert len(run_calls_with_id) >= 1
    assert run_calls_with_id[0][1].get("help") is None, (
        f"Expected help=None when identity exists; got: {run_calls_with_id[0][1].get('help')!r}"
    )


# ---------------------------------------------------------------------------
# Test 3: Button disabled when analysis is already running
# ---------------------------------------------------------------------------


def test_button_disabled_when_analysis_running():
    """Run Analysis button disabled=True when analysis_running=True; help=None."""
    mock_st = _make_mock_st({"analysis_running": True})

    # analysis_running=True will trigger the SSE streaming block; make stream
    # raise RuntimeError immediately so we don't enter a real network call
    mock_stream = MagicMock(side_effect=RuntimeError("stream abort in test"))
    mock_save = MagicMock()
    mock_go = MagicMock()

    mock_sse_client_mod = MagicMock()
    mock_sse_client_mod.stream_analysis = mock_stream
    mock_history_db_mod = MagicMock()
    mock_history_db_mod.save_analysis = mock_save

    sys_modules_patch = {
        "streamlit": mock_st,
        "plotly": MagicMock(),
        "plotly.graph_objects": mock_go,
        "business_generator.dashboard.sse_client": mock_sse_client_mod,
        "business_generator.dashboard.history_db": mock_history_db_mod,
    }

    with patch.dict("sys.modules", sys_modules_patch):
        from business_generator.dashboard import main_area
        with patch.object(main_area, "get_active", return_value=_make_identity()):
            main_area.render_main_area()

    run_calls = [
        c for c in mock_st.button.call_args_list
        if c[0] and c[0][0] == "Run Analysis"
    ]
    assert len(run_calls) >= 1, (
        f"Expected 'Run Analysis' button call; got: {mock_st.button.call_args_list}"
    )
    call_kwargs = run_calls[0][1]
    assert call_kwargs.get("disabled") is True, (
        f"Expected disabled=True when running; got: {call_kwargs}"
    )
    assert call_kwargs.get("help") is None, (
        f"Expected help=None when running; got: {call_kwargs.get('help')!r}"
    )
