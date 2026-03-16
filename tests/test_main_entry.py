"""Wave 0 test stub for DASH-01 — launch test requires live subprocess."""

import pytest


@pytest.mark.skip(reason="DASH-01: launch test requires live subprocess")
def test_main_spawns_uvicorn_and_streamlit():
    """Verify python -m business_generator spawns both processes."""
    pass
