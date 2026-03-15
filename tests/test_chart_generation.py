"""Wave 0 stubs for REPORT-03 chart extractor assertions — implemented in plan 06-04."""
import pytest


@pytest.mark.skip(reason="Wave 0 stub — implemented in plan 06-04")
def test_chart_extractor_stock_line_chart():
    """A stock chunk with >= 2 data rows produces a ChartSpec with chart_type='line' (REPORT-03)."""
    pass


@pytest.mark.skip(reason="Wave 0 stub — implemented in plan 06-04")
def test_chart_spec_data_is_plotly_figure_dict():
    """go.Figure(chart_spec.data) reconstructs from the ChartSpec.data dict without error."""
    pass


@pytest.mark.skip(reason="Wave 0 stub — implemented in plan 06-04")
def test_chart_extractor_skips_insufficient_data():
    """A stock chunk with fewer than 2 data points produces no ChartSpec."""
    pass
