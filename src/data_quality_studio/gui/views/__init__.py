"""Widoki aplikacji."""

from .cleaning_view import CleaningView
from .dashboard_view import DashboardView
from .data_view import DataView
from .history_view import HistoryView
from .quality_view import QualityView
from .visualization_view import VisualizationView

__all__ = [
    "CleaningView",
    "DashboardView",
    "DataView",
    "HistoryView",
    "QualityView",
    "VisualizationView",
]
