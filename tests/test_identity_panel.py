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
from business_generator.identity.pipeline import IdentityStatus, IdentityResult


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
# Test 1: get_active() returning None -> Generate Identity button shown (not an error)
# ---------------------------------------------------------------------------

def test_no_identity_shows_info_message():
    """When no identity is pinned, a Generate Identity button is shown (not st.error)."""
    mock_st = MagicMock()
    mock_st.session_state = {}
    mock_st.button.return_value = False

    with (
        patch("business_generator.dashboard.sidebar.st", mock_st),
        patch("business_generator.dashboard.sidebar.get_active", return_value=None),
        patch(
            "business_generator.dashboard.sidebar.list_ingested_documents",
            return_value=[],
        ),
    ):
        from business_generator.dashboard.sidebar import render_identity_section
        render_identity_section()

    # Generate Identity button should have been rendered
    generate_calls = [
        c for c in mock_st.button.call_args_list
        if c[1].get("key") == "identity_generate_btn"
    ]
    assert len(generate_calls) == 1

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


# ---------------------------------------------------------------------------
# Test 8: Generate button click calls generate_identity (IDENTITY-01)
# ---------------------------------------------------------------------------

def test_generate_button_calls_generate_identity():
    """When the generate button is clicked, generate_identity is called once."""
    mock_st = MagicMock()
    mock_st.session_state = {}
    mock_st.columns.return_value = (MagicMock(), MagicMock())

    # st.status context manager mock
    status_ctx = MagicMock()
    mock_st.status.return_value.__enter__ = MagicMock(return_value=status_ctx)
    mock_st.status.return_value.__exit__ = MagicMock(return_value=False)

    # Only the generate button returns True
    def button_side_effect(*args, **kwargs):
        return kwargs.get("key") == "identity_generate_btn"

    mock_st.button.side_effect = button_side_effect

    success_result = IdentityResult(
        status=IdentityStatus.SUCCESS,
        identity=_make_identity(),
        source_chunks=["c1"],
    )

    with (
        patch("business_generator.dashboard.sidebar.st", mock_st),
        patch("business_generator.dashboard.sidebar.get_active", return_value=None),
        patch(
            "business_generator.dashboard.sidebar.list_ingested_documents",
            return_value=[{"doc_id": "d1"}],
        ),
        patch(
            "business_generator.dashboard.sidebar.generate_identity",
            return_value=success_result,
        ) as mock_generate,
    ):
        from business_generator.dashboard.sidebar import render_identity_section
        render_identity_section()

    mock_generate.assert_called_once()


# ---------------------------------------------------------------------------
# Test 9: Generation failure uses status.update, NOT st.error (IDENTITY-01)
# ---------------------------------------------------------------------------

def test_generation_failure_uses_status_not_error():
    """On LLM_ERROR, st.error is NOT called; status context manager gets state='error'."""
    mock_st = MagicMock()
    mock_st.session_state = {}
    mock_st.columns.return_value = (MagicMock(), MagicMock())

    status_ctx = MagicMock()
    mock_st.status.return_value.__enter__ = MagicMock(return_value=status_ctx)
    mock_st.status.return_value.__exit__ = MagicMock(return_value=False)

    def button_side_effect(*args, **kwargs):
        return kwargs.get("key") == "identity_generate_btn"

    mock_st.button.side_effect = button_side_effect

    failure_result = IdentityResult(
        status=IdentityStatus.LLM_ERROR,
        error="API timeout",
    )

    with (
        patch("business_generator.dashboard.sidebar.st", mock_st),
        patch("business_generator.dashboard.sidebar.get_active", return_value=None),
        patch(
            "business_generator.dashboard.sidebar.list_ingested_documents",
            return_value=[{"doc_id": "d1"}],
        ),
        patch(
            "business_generator.dashboard.sidebar.generate_identity",
            return_value=failure_result,
        ),
    ):
        from business_generator.dashboard.sidebar import render_identity_section
        render_identity_section()

    mock_st.error.assert_not_called()
    # The status context manager's update should have been called with state="error"
    status_ctx.update.assert_called_once()
    call_kwargs = status_ctx.update.call_args[1]
    assert call_kwargs.get("state") == "error"


# ---------------------------------------------------------------------------
# Test 10: Successful generation enters edit mode (IDENTITY-02)
# ---------------------------------------------------------------------------

def test_generation_success_enters_edit_mode():
    """After successful generation, identity_edit_mode is True and session fields populated."""
    mock_st = MagicMock()
    mock_st.session_state = {}
    mock_st.columns.return_value = (MagicMock(), MagicMock())

    status_ctx = MagicMock()
    mock_st.status.return_value.__enter__ = MagicMock(return_value=status_ctx)
    mock_st.status.return_value.__exit__ = MagicMock(return_value=False)

    def button_side_effect(*args, **kwargs):
        return kwargs.get("key") == "identity_generate_btn"

    mock_st.button.side_effect = button_side_effect

    success_result = IdentityResult(
        status=IdentityStatus.SUCCESS,
        identity=_make_identity(),
        source_chunks=["c1"],
    )

    with (
        patch("business_generator.dashboard.sidebar.st", mock_st),
        patch("business_generator.dashboard.sidebar.get_active", return_value=None),
        patch(
            "business_generator.dashboard.sidebar.list_ingested_documents",
            return_value=[{"doc_id": "d1"}],
        ),
        patch(
            "business_generator.dashboard.sidebar.generate_identity",
            return_value=success_result,
        ),
    ):
        from business_generator.dashboard.sidebar import render_identity_section
        render_identity_section()

    assert mock_st.session_state.get("identity_edit_mode") is True
    assert mock_st.session_state.get("ie_company_name") == "Acme Corp"


# ---------------------------------------------------------------------------
# Test 11: First-time approve pins the identity and exits edit mode (IDENTITY-02)
# ---------------------------------------------------------------------------

def test_first_time_approve_pins_identity():
    """Clicking confirm on first-time pin calls approve_identity and exits edit mode."""
    identity = _make_identity()

    mock_st = MagicMock()
    mock_st.session_state = {
        "identity_edit_mode": True,
        "_ie_is_first_pin": True,
        "identity_pending_save": True,
        "ie_company_name": identity.company_name,
        "ie_industry": identity.industry,
        "ie_core_products": "\n".join(identity.core_products),
        "ie_differentiators": "\n".join(identity.differentiators),
        "ie_strategic_priorities": "\n".join(identity.strategic_priorities),
        "ie_additional_context": identity.additional_context or "",
        "_ie_orig_identity": identity,
    }
    mock_st.columns.return_value = (MagicMock(), MagicMock())
    mock_st.text_input.return_value = identity.company_name

    def text_area_side_effect(*args, **kwargs):
        key = kwargs.get("key", "")
        return mock_st.session_state.get(key, "Widget A\nWidget B")

    mock_st.text_area.side_effect = text_area_side_effect

    def button_side_effect(*args, **kwargs):
        return kwargs.get("key") == "identity_confirm_btn"

    mock_st.button.side_effect = button_side_effect

    approve_result = IdentityResult(
        status=IdentityStatus.SUCCESS,
        identity=identity,
    )

    with (
        patch("business_generator.dashboard.sidebar.st", mock_st),
        patch("business_generator.dashboard.sidebar.get_active", return_value=None),
        patch(
            "business_generator.dashboard.sidebar.list_ingested_documents",
            return_value=[],
        ),
        patch(
            "business_generator.dashboard.sidebar.approve_identity",
            return_value=approve_result,
        ) as mock_approve,
    ):
        from business_generator.dashboard.sidebar import render_identity_section
        render_identity_section()

    mock_approve.assert_called_once()
    assert mock_st.session_state.get("identity_edit_mode") is False


# ---------------------------------------------------------------------------
# Test 12: Generate button disabled when no documents (DASH-04)
# ---------------------------------------------------------------------------

def test_generate_button_disabled_when_no_docs():
    """Generate button is rendered with disabled=True when no documents are ingested."""
    mock_st = MagicMock()
    mock_st.session_state = {}
    mock_st.columns.return_value = (MagicMock(), MagicMock())
    mock_st.button.return_value = False

    with (
        patch("business_generator.dashboard.sidebar.st", mock_st),
        patch("business_generator.dashboard.sidebar.get_active", return_value=None),
        patch(
            "business_generator.dashboard.sidebar.list_ingested_documents",
            return_value=[],
        ),
    ):
        from business_generator.dashboard.sidebar import render_identity_section
        render_identity_section()

    # Find the generate button call and verify it had disabled=True
    generate_calls = [
        c for c in mock_st.button.call_args_list
        if c[1].get("key") == "identity_generate_btn"
    ]
    assert len(generate_calls) == 1
    assert generate_calls[0][1].get("disabled") is True


# ---------------------------------------------------------------------------
# Test 13: Generate button enabled when documents are present (DASH-04)
# ---------------------------------------------------------------------------

def test_generate_button_enabled_when_docs_present():
    """Generate button is rendered with disabled=False when documents are ingested."""
    mock_st = MagicMock()
    mock_st.session_state = {}
    mock_st.columns.return_value = (MagicMock(), MagicMock())
    mock_st.button.return_value = False

    with (
        patch("business_generator.dashboard.sidebar.st", mock_st),
        patch("business_generator.dashboard.sidebar.get_active", return_value=None),
        patch(
            "business_generator.dashboard.sidebar.list_ingested_documents",
            return_value=[{"doc_id": "d1"}],
        ),
    ):
        from business_generator.dashboard.sidebar import render_identity_section
        render_identity_section()

    generate_calls = [
        c for c in mock_st.button.call_args_list
        if c[1].get("key") == "identity_generate_btn"
    ]
    assert len(generate_calls) == 1
    assert generate_calls[0][1].get("disabled") is False


# ---------------------------------------------------------------------------
# Test 14: Diff shown in expander on re-generation (DASH-04)
# ---------------------------------------------------------------------------

def test_regen_diff_shown_in_expander():
    """During re-gen review, st.expander is called with 'changes' and st.code is called."""
    identity = _make_identity()
    diff_text = "--- old\n+++ new\n@@ -1 +1 @@\n-old line\n+new line"

    mock_st = MagicMock()
    mock_st.session_state = {
        "identity_edit_mode": True,
        "_ie_is_first_pin": False,
        "_ie_generation_diff": diff_text,
        "identity_pending_save": False,
        "ie_company_name": identity.company_name,
        "ie_industry": identity.industry,
        "ie_core_products": "\n".join(identity.core_products),
        "ie_differentiators": "\n".join(identity.differentiators),
        "ie_strategic_priorities": "\n".join(identity.strategic_priorities),
        "ie_additional_context": identity.additional_context or "",
        "_ie_orig_identity": identity,
    }
    mock_st.columns.return_value = (MagicMock(), MagicMock())
    mock_st.button.return_value = False
    mock_st.text_input.return_value = identity.company_name
    mock_st.text_area.return_value = ""

    # expander context manager
    expander_ctx = MagicMock()
    mock_st.expander.return_value.__enter__ = MagicMock(return_value=expander_ctx)
    mock_st.expander.return_value.__exit__ = MagicMock(return_value=False)

    with (
        patch("business_generator.dashboard.sidebar.st", mock_st),
        patch("business_generator.dashboard.sidebar.get_active", return_value=None),
        patch(
            "business_generator.dashboard.sidebar.list_ingested_documents",
            return_value=[],
        ),
    ):
        from business_generator.dashboard.sidebar import render_identity_section
        render_identity_section()

    # st.expander should be called with a label containing "changes"
    expander_calls = mock_st.expander.call_args_list
    assert any(
        "changes" in str(c).lower() for c in expander_calls
    ), f"Expected expander call with 'changes', got: {expander_calls}"
    # st.code should be called (to show the diff)
    mock_st.code.assert_called()
