"""Request models for the indicators API."""
from dataclasses import dataclass
from typing import Dict, Any, List


@dataclass
class EvaluateSignalRequest:
    """Request to evaluate a signal against market data."""
    signal_name: str
    market_data: List[Dict[str, Any]]
    parameters: Dict[str, Any]


@dataclass
class ValidateSignalParamsRequest:
    """Request to validate signal parameters."""
    signal_name: str
    parameters: Dict[str, Any]

