"""Report generation subpackage — Phase 6."""

__all__ = ["ReportError", "generate_report"]


class ReportError(Exception):
    pass


generate_report = None  # Wired in plan 06-05
