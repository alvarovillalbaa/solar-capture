"""Deterministic EN-01 sensitivity interfaces; no physical validation implied."""

from .model import simulate, validate_design, validate_scenario
from .comparison import compare

__all__ = ["simulate", "compare", "validate_design", "validate_scenario"]
__version__ = "0.1.0"
