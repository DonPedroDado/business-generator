"""Main content area for the Market Trend Analyzer dashboard.

Exports:
    render_main_area() — blend slider, question form, SSE consumer, stage log display
    _compute_blend_preview() — pure function for blend ratio preview math
"""

from __future__ import annotations


def _compute_blend_preview(blend_pct: int, k: int = 10) -> tuple[int, int]:
    """Compute estimated market and internal chunk counts from a blend percentage.

    Args:
        blend_pct: Integer 0-100. 0 = all internal, 100 = all market.
        k: Total chunk budget. Default 10.

    Returns:
        (est_market, est_internal) where est_market + est_internal == k.
    """
    est_market = round(k * blend_pct / 100)
    est_internal = k - est_market
    return est_market, est_internal


def render_main_area() -> None:
    """Render the main analysis content area.

    Contains:
    - Blend ratio slider with live preview
    - Question input form
    - SSE-driven stage log display while analysis runs
    - Placeholder for report display (filled in plan 07-05)
    """
    import streamlit as st
    from business_generator.dashboard.sse_client import stream_analysis

    st.title("Market Trend Analyzer")

    # --- Blend ratio slider ---
    st.subheader("Blend Ratio")
    blend = st.slider(
        "Market \u2190 \u2192 Internal",
        min_value=0,
        max_value=100,
        value=st.session_state.get("blend_ratio", 70),
        format="%d%%",
    )
    st.session_state["blend_ratio"] = blend
    est_market, est_internal = _compute_blend_preview(blend)
    st.caption(
        f"{blend}% market / {100 - blend}% internal"
        f"  \u00b7  Est. ~{est_market} market / ~{est_internal} internal signals"
    )

    # --- Question input ---
    st.subheader("Analysis Question")
    question = st.text_area(
        "Enter your strategic question:",
        key="question_input",
        height=80,
        placeholder="e.g. Should we expand into Southeast Asia in 2026?",
    )

    submit_disabled = st.session_state.get("analysis_running", False)
    submitted = st.button("Run Analysis", disabled=submit_disabled, type="primary")

    if submitted and question.strip():
        st.session_state["analysis_running"] = True
        st.session_state["last_result"] = None
        st.rerun()

    # --- SSE streaming during analysis ---
    if st.session_state.get("analysis_running", False):
        st.info("Analysis running... (this may take 30-90 seconds)")
        stage_placeholder = st.empty()
        try:
            result_dict = stream_analysis(
                question=st.session_state.get("question_input", ""),
                blend_ratio=st.session_state["blend_ratio"] / 100.0,
                stage_log_placeholder=stage_placeholder,
            )
            st.session_state["last_result"] = result_dict
        except RuntimeError as e:
            st.error(f"Analysis failed: {e}")
        finally:
            st.session_state["analysis_running"] = False
        st.rerun()

    # --- Placeholder for report display (plan 07-05 fills this in) ---
    if st.session_state.get("last_result"):
        st.divider()
        st.success("Analysis complete \u2014 see report below.")
        # render_report() will be added in plan 07-05
