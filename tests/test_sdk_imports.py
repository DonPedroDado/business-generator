"""Wave 0 stub: Top-level import smoke tests for the business_generator SDK.

These tests verify that the public API surface of `business_generator` is
importable from the top-level namespace. They are written before any
implementation — most will FAIL (RED) until __init__.py re-exports and
AsyncAnalyzer is added in Plan 02/03.

SDK-01: Public API surface exposed via top-level package imports.
"""
from __future__ import annotations


def test_analyzer_importable():
    """Analyzer is re-exported from the top-level package namespace."""
    from business_generator import Analyzer
    assert Analyzer is not None


def test_async_analyzer_importable():
    """AsyncAnalyzer is re-exported from the top-level package namespace.

    FAILS until Plan 03 adds AsyncAnalyzer to analyzer.py and __init__.py
    re-exports it without a try/except guard.
    """
    from business_generator import AsyncAnalyzer  # noqa: F401
    assert AsyncAnalyzer is not None


def test_result_types_importable():
    """AnalysisResult, SourceRef, and ChartSpec are importable from top-level."""
    from business_generator import AnalysisResult, SourceRef, ChartSpec
    assert AnalysisResult is not None
    assert SourceRef is not None
    assert ChartSpec is not None


def test_config_error_importable():
    """ConfigError is importable from the top-level package namespace."""
    from business_generator import ConfigError
    assert ConfigError is not None
