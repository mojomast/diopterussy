"""Diopter: optical lens metaphors for small-business focus and capacity."""

from .core import (
    CapacityAnalysis,
    DiopterReport,
    FocusScore,
    ServiceRecord,
    analyze_records,
    analyze_capacity,
    load_csv,
    score_service,
)

__all__ = [
    "CapacityAnalysis",
    "DiopterReport",
    "FocusScore",
    "ServiceRecord",
    "analyze_records",
    "analyze_capacity",
    "load_csv",
    "score_service",
]

__version__ = "0.1.0"
