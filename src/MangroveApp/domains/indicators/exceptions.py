"""
Indicators Domain Exceptions

Custom exceptions for the indicators/signals domain.
"""


class SignalError(Exception):
    """Base exception for signal domain errors."""
    pass


class SignalNotFoundError(SignalError):
    """Raised when a signal is not found."""
    pass


class DuplicateSignalError(SignalError):
    """Raised when attempting to create a signal with a duplicate name."""
    pass


class InvalidSignalError(SignalError):
    """Raised when signal data is invalid."""
    pass


class SignalValidationError(SignalError):
    """Raised when signal validation fails."""
    pass

