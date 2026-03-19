"""Main content area for the Market Trend Analyzer dashboard.

Exports:
    render_main_area() — blend slider, question form, SSE consumer, stage log display
    render_report() — renders AnalysisResult dict as full report with charts, citations, warnings
    _compute_blend_preview() — pure function for blend ratio preview math
"""

from __future__ import annotations

from business_generator.identity.store import get_active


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


def render_report(result_dict: dict) -> None:
    """Render an AnalysisResult dict as a full report.

    Renders in order: warning banners, narrative, Plotly charts, citation panel.

    Args:
        result_dict: Dict representation of AnalysisResult with keys:
            narrative (str), sources (list), charts_data (list), warnings (list).
    """
    import plotly.graph_objects as go
    import streamlit as st

    narrative = result_dict.get("narrative", "")
    sources = result_dict.get("sources", [])
    charts_data = result_dict.get("charts_data", [])
    warnings = result_dict.get("warnings", [])

    # Warnings first — yellow banners, prominent
    for w in warnings:
        st.warning(w)

    # Narrative
    st.markdown("## Analysis Report")
    st.markdown(narrative)

    # Charts
    if charts_data:
        st.markdown("## Charts")
        for chart in charts_data:
            st.subheader(chart.get("title", "Chart"))
            fig = go.Figure(chart["data"])
            st.plotly_chart(fig, width="stretch")  # NOT use_container_width

    # Citation panel — collapsible
    if sources:
        with st.expander(f"Sources ({len(sources)} cited)", expanded=False):
            for i, src in enumerate(sources, 1):
                excerpt = src.get("excerpt", "")
                truncated = excerpt[:120] + "..." if len(excerpt) > 120 else excerpt
                st.markdown(f"**[{i}] {src.get('source_label', src.get('doc_id', '?'))}**")
                st.caption(truncated)


def render_main_area() -> None:
    """Render the main analysis content area.

    Contains:
    - Blend ratio slider with live preview
    - Question input form
    - SSE-driven stage log display while analysis runs
    - Report display after analysis completes
    """
    import streamlit as st
    from business_generator.dashboard.sse_client import stream_analysis
    from business_generator.dashboard.history_db import save_analysis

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

    analysis_running = st.session_state.get("analysis_running", False)
    no_identity = get_active() is None
    submit_disabled = analysis_running or no_identity
    submit_help = "Pin a company identity first" if no_identity else None
    submitted = st.button(
        "Run Analysis",
        key="run_analysis_btn",
        disabled=submit_disabled,
        type="primary",
        help=submit_help,
    )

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
            save_analysis(
                question=st.session_state.get("question_input", ""),
                blend_ratio=st.session_state["blend_ratio"] / 100.0,
                result_dict=result_dict,
            )
            st.session_state["last_result"] = result_dict
        except RuntimeError as e:
            st.error(f"Analysis failed: {e}")
        finally:
            st.session_state["analysis_running"] = False
        st.rerun()

    # --- Report display ---
    if st.session_state.get("last_result"):
        st.divider()
        render_report(st.session_state["last_result"])
