"""Wave 0 test stub for DASH-01 — FastAPI /analyze SSE requires running server."""

import pytest


@pytest.mark.skip(reason="DASH-01: FastAPI /analyze SSE endpoint requires running server")
def test_analyze_sse_endpoint_streams_stage_events():
    """Verify POST /analyze returns SSE stream of StageEvent objects."""
    pass
