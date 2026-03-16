"""Tests for blend ratio preview math and stage log rendering — DASH-03."""

import pytest


# ---------------------------------------------------------------------------
# Blend preview math
# ---------------------------------------------------------------------------

def test_blend_preview_all_internal():
    """blend_pct=0 -> (0, 10): all chunks from internal."""
    from business_generator.dashboard.main_area import _compute_blend_preview

    est_market, est_internal = _compute_blend_preview(0)
    assert est_market == 0
    assert est_internal == 10


def test_blend_preview_all_market():
    """blend_pct=100 -> (10, 0): all chunks from market."""
    from business_generator.dashboard.main_area import _compute_blend_preview

    est_market, est_internal = _compute_blend_preview(100)
    assert est_market == 10
    assert est_internal == 0


def test_blend_preview_70_market():
    """blend_pct=70 -> (7, 3)."""
    from business_generator.dashboard.main_area import _compute_blend_preview

    est_market, est_internal = _compute_blend_preview(70)
    assert est_market == 7
    assert est_internal == 3


def test_blend_preview_50_50():
    """blend_pct=50 -> (5, 5)."""
    from business_generator.dashboard.main_area import _compute_blend_preview

    est_market, est_internal = _compute_blend_preview(50)
    assert est_market == 5
    assert est_internal == 5


def test_blend_preview_sums_to_k():
    """est_market + est_internal always == k (default k=10)."""
    from business_generator.dashboard.main_area import _compute_blend_preview

    for pct in range(0, 101, 10):
        m, i = _compute_blend_preview(pct)
        assert m + i == 10, f"blend_pct={pct}: {m} + {i} != 10"


# ---------------------------------------------------------------------------
# Stage log rendering
# ---------------------------------------------------------------------------

def test_stage_log_all_missing():
    """All 8 stages missing -> 8 lines each with '○' symbol."""
    from business_generator.dashboard.sse_client import _render_stage_log

    output = _render_stage_log({})
    lines = [ln for ln in output.split("\n\n") if ln.strip()]
    assert len(lines) == 8
    for line in lines:
        assert "○" in line, f"Expected '○' in line: {line!r}"


def test_stage_log_running():
    """Stage with status='running' -> '◆' prefix."""
    from business_generator.dashboard.sse_client import _render_stage_log

    stages = {"news": {"status": "running", "message": "Fetching news", "elapsed_s": 0.5}}
    output = _render_stage_log(stages)
    assert "◆ Fetching news..." in output


def test_stage_log_done():
    """Stage with status='done' -> '✔' prefix + elapsed time."""
    from business_generator.dashboard.sse_client import _render_stage_log

    stages = {"stock": {"status": "done", "message": "Stock data fetched", "elapsed_s": 2.3}}
    output = _render_stage_log(stages)
    assert "✔ Stock data fetched  2.3s" in output


def test_stage_log_failed():
    """Stage with status='failed' -> '✗' prefix."""
    from business_generator.dashboard.sse_client import _render_stage_log

    stages = {"reddit": {"status": "failed", "message": "Reddit API unavailable", "elapsed_s": 5.0}}
    output = _render_stage_log(stages)
    assert "✗ Reddit API unavailable" in output
