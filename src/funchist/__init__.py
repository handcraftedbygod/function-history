"""Function history viewer for a local git repository."""

from funchist.history import trace_function
from funchist.models import HistoryReport

__all__ = ["HistoryReport", "trace_function"]
__version__ = "0.1.0"
