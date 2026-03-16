"""Streamlit app entrypoint — Market Trend Analyzer dashboard."""

import streamlit as st

from business_generator.dashboard.history_db import init_db

# Ensure DB exists on startup
init_db()

st.set_page_config(
    page_title="Market Trend Analyzer",
    layout="wide",
    page_icon="📊",
)

# Initialize session state
if "blend_ratio" not in st.session_state:
    st.session_state.blend_ratio = 70

if "analysis_running" not in st.session_state:
    st.session_state.analysis_running = False

if "last_result" not in st.session_state:
    st.session_state.last_result = None

if "loaded_history_id" not in st.session_state:
    st.session_state.loaded_history_id = None

# Render sidebar
try:
    from business_generator.dashboard.sidebar import render_sidebar

    render_sidebar()
except ImportError:
    st.sidebar.write("sidebar")

# Render main area
try:
    from business_generator.dashboard.main_area import render_main_area

    render_main_area()
except ImportError:
    st.write("main")
