"""
Indicators domain - Signal and indicator management.

Provides reusable signal (trading rule) infrastructure for:
- AI Copilot signal generation
- Strategy composition
- Signal discovery and search
- Signal validation and metadata
"""

from .db import SignalDataLayer
from .domain_models.entities import Signal, SignalMetadata
from .exceptions import (
    SignalError,
    SignalNotFoundError,
    DuplicateSignalError,
    InvalidSignalError,
    SignalValidationError,
)

__all__ = [
    "SignalDataLayer",
    "Signal",
    "SignalMetadata",
    "SignalError",
    "SignalNotFoundError",
    "DuplicateSignalError",
    "InvalidSignalError",
    "SignalValidationError",
]

