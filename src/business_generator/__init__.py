__version__ = "0.1.0"

from business_generator.analyzer import (
    Analyzer,
    AnalysisResult,
    SourceRef,
    ChartSpec,
)
from business_generator.config_loader import ConfigError

try:
    from business_generator.analyzer import AsyncAnalyzer  # noqa: F401
except ImportError:
    pass  # Plan 03 adds AsyncAnalyzer — guard removed then

__all__ = [
    "Analyzer",
    "AsyncAnalyzer",
    "AnalysisResult",
    "SourceRef",
    "ChartSpec",
    "ConfigError",
    "__version__",
]
