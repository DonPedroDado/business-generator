"""Unit tests for render_identity_section() in dashboard/sidebar.py.

Tests use unittest.mock to patch streamlit and identity.store so no Streamlit
runtime or SQLite database is required.

Adapted to actual CompanyIdentity fields:
    company_name, industry, core_products, differentiators,
    strategic_priorities, additional_context
"""

from __future__ import annotations

from unittest.mock import MagicMock, patch, call

import pytest

from business_generator.identity.models import CompanyIdentity


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_identity(**overrides) -> CompanyIdentity:
    """Return a minimal valid CompanyIdentity, with optional field overrides."""
    defaults = dict(
        company_name="Acme Corp",
        industry="Technology",
        core_products=["Widget A", "Widget B"],
        differentiators=["Best quality", "Lowest cost"],
        strategic_priorities=["Expand market", "Innovate products"],
        additional_context="A leading tech company.",
    )
    defaults.update(overrides)
    return CompanyIdentity(**defaults)


# ---------------------------------------------------------------------------
# Test 1: get_active() returning None -> info message shown (not an error)
# ---------------------------------------------------------------------------

def test_no_identity_shows_info_message():
    """When no identity is pinned, an info message is shown (not st.error)."""
    mock_st = MagicMock()
    mock_st.session_state = {}

    with (
        patch("business_generator.dashboard.sidebar.st", mock_st),
        patch("business_generator.dashboard.sidebar.get_active", return_value=None),
    ):
        from business_generator.dashboard.sidebar import render_identity_section
        render_identity_section()

    # st.info should have been called
    mock_st.info.assert_called_once()
    info_msg = mock_st.info.call_args[0][0]
    assert "upload" in info_msg.lower() or "no company" in info_msg.lower()

    # st.error must NOT have been called
    mock_st.error.assert_not_called()


# ---------------------------------------------------------------------------
# Test 2: _identity_fields_from_session() assembles CompanyIdentity from
# session_state edit keys correctly
# ---------------------------------------------------------------------------

def test_identity_fields_from_session_assembles_correctly():
    """_identity_fields_from_session() maps ie_* keys to CompanyIdentity fields."""
    from business_generator.dashboard.sidebar import _identity_fields_from_session

    session_state = {
        "ie_company_name": "Beta Ltd",
        "ie_industry": "Finance",
        "ie_core_products": "Product X\nProduct Y\n",
        "ie_differentiators": "Fast\nReliable",
        "ie_strategic_priorities": "Growth\nRetention\n",
        "ie_additional_context": "Context here.",
        # preserve-from-existing field
        "_ie_orig_identity": _make_identity(),
    }

    identity = _identity_fields_from_session(session_state)

    assert isinstance(identity, CompanyIdentity)
    assert identity.company_name == "Beta Ltd"
    assert identity.industry == "Finance"
    assert identity.core_products == ["Product X", "Product Y"]
    assert identity.differentiators == ["Fast", "Reliable"]
    assert identity.strategic_priorities == ["Growth", "Retention"]
    assert identity.additional_context == "Context here."


# ---------------------------------------------------------------------------
# Test 3: Display mode shows company_name and industry
# ---------------------------------------------------------------------------

def test_display_mode_shows_company_name_and_industry():
    """In display mode, company_name and industry are rendered in the sidebar."""
    identity = _make_identity(company_name="GlobalTech", industry="Software")

    mock_st = MagicMock()
    mock_st.session_state = {"identity_edit_mode": False}

    with (
        patch("business_generator.dashboard.sidebar.st", mock_st),
        patch("business_generator.dashboard.sidebar.get_active", return_value=identity),
    ):
        from business_generator.dashboard.sidebar import render_identity_section
        render_identity_section()

    # At least one of the markdown/write calls should include the company name
    all_calls = (
        mock_st.markdown.call_args_list
        + mock_st.write.call_args_list
    )
    combined_output = " ".join(str(c) for c in all_calls)
    assert "GlobalTech" in combined_output
    assert "Software" in combined_output


# ---------------------------------------------------------------------------
# Test 4: List-type fields stored as newline-separated strings; parsed back
#         to list by splitting on newlines and stripping empty strings
# ---------------------------------------------------------------------------

def test_list_fields_round_trip_through_newline_splitting():
    """List fields survive a newline-join / splitlines round-trip correctly."""
    items = ["Alpha", "Beta", "", "  Gamma  "]
    joined = "\n".join(items)

    # Mimic the parsing logic in render_identity_section / _identity_fields_from_session
    parsed = [p.strip() for p in joined.splitlines() if p.strip()]

    assert parsed == ["Alpha", "Beta", "Gamma"]


# ---------------------------------------------------------------------------
# Test 5: Session state key "identity_edit_mode" False -> display mode rendered
# ---------------------------------------------------------------------------

def test_display_mode_not_edit_mode_when_flag_false():
    """With identity_edit_mode=False, text_input widgets are NOT rendered."""
    identity = _make_identity()

    mock_st = MagicMock()
    mock_st.session_state = {"identity_edit_mode": False}
    mock_st.button.return_value = False  # no button clicks

    with (
        patch("business_generator.dashboard.sidebar.st", mock_st),
        patch("business_generator.dashboard.sidebar.get_active", return_value=identity),
    ):
        from business_generator.dashboard.sidebar import render_identity_section
        render_identity_section()

    # text_input should NOT be called in display mode
    mock_st.text_input.assert_not_called()


# ---------------------------------------------------------------------------
# Test 6: Session state key "identity_edit_mode" True -> edit mode rendered
# ---------------------------------------------------------------------------

def test_edit_mode_renders_text_inputs():
    """With identity_edit_mode=True, text_input/text_area widgets are rendered."""
    identity = _make_identity()

    mock_st = MagicMock()
    mock_st.session_state = {
        "identity_edit_mode": True,
        "identity_pending_save": False,
        "ie_company_name": identity.company_name,
        "ie_industry": identity.industry,
        "ie_core_products": "\n".join(identity.core_products),
        "ie_differentiators": "\n".join(identity.differentiators),
        "ie_strategic_priorities": "\n".join(identity.strategic_priorities),
        "ie_additional_context": identity.additional_context or "",
        "_ie_orig_identity": identity,
    }
    mock_st.button.return_value = False
    mock_st.columns.return_value = (MagicMock(), MagicMock())
    mock_st.text_input.return_value = identity.company_name

    with (
        patch("business_generator.dashboard.sidebar.st", mock_st),
        patch("business_generator.dashboard.sidebar.get_active", return_value=identity),
    ):
        from business_generator.dashboard.sidebar import render_identity_section
        render_identity_section()

    # text_input should be called in edit mode (at least company_name and industry)
    assert mock_st.text_input.call_count >= 2


# ---------------------------------------------------------------------------
# Test 7: "identity_pending_save" True -> confirmation prompt visible
# ---------------------------------------------------------------------------

def test_pending_save_shows_confirmation_prompt():
    """With identity_pending_save=True, a warning/confirmation is rendered."""
    identity = _make_identity()

    mock_st = MagicMock()
    mock_st.session_state = {
        "identity_edit_mode": True,
        "identity_pending_save": True,
        "ie_company_name": identity.company_name,
        "ie_industry": identity.industry,
        "ie_core_products": "\n".join(identity.core_products),
        "ie_differentiators": "\n".join(identity.differentiators),
        "ie_strategic_priorities": "\n".join(identity.strategic_priorities),
        "ie_additional_context": identity.additional_context or "",
        "_ie_orig_identity": identity,
    }
    mock_st.button.return_value = False
    mock_st.columns.return_value = (MagicMock(), MagicMock())
    mock_st.text_input.return_value = identity.company_name
    mock_st.text_area.return_value = ""

    with (
        patch("business_generator.dashboard.sidebar.st", mock_st),
        patch("business_generator.dashboard.sidebar.get_active", return_value=identity),
    ):
        from business_generator.dashboard.sidebar import render_identity_section
        render_identity_section()

    # st.warning should be called when pending_save is True
    mock_st.warning.assert_called_once()
    warning_msg = mock_st.warning.call_args[0][0]
    assert "confirm" in warning_msg.lower() or "re-pin" in warning_msg.lower()
